from flask import request, jsonify
from sqlalchemy import desc
from datetime import datetime, timezone

from ...extensions import db
from ...models import Product, PriceHistory, ScrapeLog
from ...scraper.scraper import scrape_product
from . import api_bp

def _utcnow():
    return datetime.now(timezone.utc)

@api_bp.post("/scrape")
def api_scrape():
    data = request.get_json(silent=True) or {}
    url = data.get("url")
    if not url:
        return jsonify({"error": "Missing 'url'"}), 400

    log = ScrapeLog(url=url, status="pending", started_at=_utcnow())
    db.session.add(log)
    db.session.commit()

    try:
        result = scrape_product(url)
        product = Product.query.filter_by(url=url).first()
        if product is None:
            product = Product(url=url)
            db.session.add(product)

        # Update fields
        product.domain = result.get("domain")
        product.title = result.get("title")
        product.price_current = result.get("price_current")
        product.currency = result.get("currency")
        product.rating = result.get("rating")
        product.reviews_count = result.get("reviews_count")
        product.availability = result.get("availability")
        product.seller = result.get("seller")
        product.last_scraped_at = _utcnow()

        # Price history append (if price present)
        if result.get("price_current") is not None:
            ph = PriceHistory(
                product=product,
                price=result["price_current"],
                currency=result.get("currency"),
                scraped_at=_utcnow()
            )
            db.session.add(ph)

        db.session.commit()

        log.status = "success"
        log.finished_at = _utcnow()
        db.session.commit()

        return jsonify({"product_id": product.id, "product": _serialize_product(product)}), 201
    except Exception as e:
        db.session.rollback()
        log.status = "error"
        log.error_message = str(e)
        log.finished_at = _utcnow()
        db.session.commit()
        return jsonify({"error": "scrape_failed", "details": str(e)}), 500

@api_bp.get("/products")
def list_products():
    limit = request.args.get("limit", default=20, type=int)
    q = Product.query.order_by(desc(Product.created_at)).limit(min(limit, 100))
    return jsonify([_serialize_product(p) for p in q.all()])

@api_bp.get("/products/<int:pid>")
def get_product(pid):
    p = Product.query.get_or_404(pid)
    return jsonify(_serialize_product(p))

@api_bp.get("/products/<int:pid>/history")
def product_history(pid):
    p = Product.query.get_or_404(pid)
    items = [
        {
            "t": ph.scraped_at.isoformat(),
            "price": ph.price,
            "currency": ph.currency,
        }
        for ph in p.price_history
    ]
    # sort by time ascending for chart
    items.sort(key=lambda x: x["t"])
    return jsonify(items)

def _serialize_product(p: Product):
    return {
        "id": p.id,
        "url": p.url,
        "domain": p.domain,
        "title": p.title,
        "price_current": p.price_current,
        "currency": p.currency,
        "rating": p.rating,
        "reviews_count": p.reviews_count,
        "availability": p.availability,
        "seller": p.seller,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "last_scraped_at": p.last_scraped_at.isoformat() if p.last_scraped_at else None,
    }
