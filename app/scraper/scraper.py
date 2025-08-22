import re
import time
import math
from urllib.parse import urlparse
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.flipkart.com/",
    "DNT": "1",
    "Connection": "keep-alive",
}


class ScrapeResult(dict):
    """Typed-ish dict for scraped product data."""
    required_keys = ["url"]
    optional_keys = [
        "domain","title","price_current","currency","rating","reviews_count",
        "availability","seller","last_scraped_at"
    ]

def parse_price_to_float(text):
    if text is None:
        return None
    # Remove currency symbols and thousands separators
    cleaned = re.sub(r"[\s,₹$€£]", "", text)
    cleaned = cleaned.replace(" ", "")
    # Replace common decimal separators (best effort)
    cleaned = cleaned.replace("٫", ".").replace("٬", "")
    # Extract first number (supports decimals)
    m = re.search(r"\d+(?:\.\d+)?", cleaned)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None

def _extract_text(el):
    return el.get_text(strip=True) if el else None

def _safe_int(s):
    if not s:
        return None
    m = re.search(r"\d[\d,]*", s)
    if not m:
        return None
    return int(m.group(0).replace(",", ""))

def scrape_product(url: str) -> ScrapeResult:
    """Fetch a product-like page and extract common stats.

    Notes:
      - This performs a single fetch with a realistic User-Agent.
      - Some sites render content via JS or have anti-bot protections.
      - For such cases, consider Playwright and/or background jobs with retries.
    """
    t0 = time.time()
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    domain = urlparse(url).netloc.lower()

    # Try domain-specific extraction first (Amazon).
    if "amazon." in domain:
        data = _parse_amazon(soup)
    else:
        data = {}

    # Fallback to generic meta-based extraction.
    data = {**_parse_generic_meta(soup), **data}

    # Normalize & finalize
    result = ScrapeResult(
        url=url,
        domain=domain,
        title=data.get("title"),
        price_current=data.get("price_current"),
        currency=data.get("currency"),
        rating=data.get("rating"),
        reviews_count=data.get("reviews_count"),
        availability=data.get("availability"),
        seller=data.get("seller"),
        last_scraped_at=datetime.now(timezone.utc).isoformat()
    )
    return result

def _parse_amazon(soup: BeautifulSoup) -> dict:
    """Best-effort Amazon product page parsing (selectors may change)."""
    title = _extract_text(soup.select_one("#productTitle"))

    # Price: try multiple locations
    price_text = None
    price_el = soup.select_one("#corePrice_feature_div .a-offscreen")
    if not price_el:
        # Sometimes present as whole + fraction
        whole = _extract_text(soup.select_one(".a-price .a-price-whole"))
        frac = _extract_text(soup.select_one(".a-price .a-price-fraction"))
        if whole:
            price_text = f"{whole}.{frac or '00'}"
    else:
        price_text = _extract_text(price_el)

    price_val = parse_price_to_float(price_text)

    # Currency heuristic (₹, $, £, €, etc.)
    currency = None
    cur_el = soup.select_one("#corePrice_feature_div .a-offscreen")
    if cur_el and cur_el.text.strip():
        txt = cur_el.text.strip()
        if "₹" in txt:
            currency = "INR"
        elif "$" in txt:
            currency = "USD"
        elif "€" in txt:
            currency = "EUR"
        elif "£" in txt:
            currency = "GBP"

    # Rating
    rating_text = _extract_text(soup.select_one("span[data-hook='rating-out-of-text']"))
    if not rating_text:
        rating_text = _extract_text(soup.select_one("span.a-icon-alt"))
    rating = None
    if rating_text:
        m = re.search(r"[0-9]+(?:\.[0-9])?", rating_text)
        if m:
            try:
                rating = float(m.group(0))
            except ValueError:
                rating = None

    # Reviews count
    reviews = _extract_text(soup.select_one("#acrCustomerReviewText"))
    reviews_count = _safe_int(reviews)

    # Availability
    availability = _extract_text(soup.select_one("#availability .a-color-success"))         or _extract_text(soup.select_one("#availability .a-color-state"))

    # Seller (best effort)
    seller = _extract_text(soup.select_one("#sellerProfileTriggerId"))         or _extract_text(soup.select_one("#tabular-buybox .tabular-buybox-text"))

    return {
        "title": title,
        "price_current": price_val,
        "currency": currency,
        "rating": rating,
        "reviews_count": reviews_count,
        "availability": availability,
        "seller": seller,
    }

def _parse_generic_meta(soup: BeautifulSoup) -> dict:
    """Generic extraction from OG & product meta tags."""
    data = {}
    # Title
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        data["title"] = data.get("title") or og_title["content"].strip()

    # Price + currency (OpenGraph or microdata)
    og_price = soup.find("meta", property="product:price:amount")
    og_currency = soup.find("meta", property="product:price:currency")
    if og_price and og_price.get("content"):
        data["price_current"] = data.get("price_current") or parse_price_to_float(og_price["content"])
    if og_currency and og_currency.get("content"):
        data["currency"] = data.get("currency") or og_currency["content"].strip().upper()

    # Rating
    rating_val = soup.find("meta", itemprop="ratingValue") or soup.find("meta", property="og:rating")
    if rating_val and rating_val.get("content"):
        try:
            data["rating"] = data.get("rating") or float(rating_val["content"])
        except ValueError:
            pass

    # Reviews count
    rev_count = soup.find("meta", itemprop="reviewCount")
    if rev_count and rev_count.get("content"):
        try:
            data["reviews_count"] = data.get("reviews_count") or int(rev_count["content"])
        except ValueError:
            pass

    # Availability
    availability = soup.find("link", itemprop="availability") or soup.find("meta", property="product:availability")
    if availability and availability.get("href"):
        data["availability"] = data.get("availability") or availability["href"].split('/')[-1]

    return data
