from flask import render_template, request, redirect, url_for, flash
from sqlalchemy import desc
from datetime import datetime, timezone

from ...extensions import db
from ...models import Product, PriceHistory, ScrapeLog
from ...scraper.scraper import scrape_product
from . import main_bp

def _utcnow():
    return datetime.now(timezone.utc)

@main_bp.get("/")
def index():
    recent = Product.query.order_by(desc(Product.created_at)).limit(10).all()
    return render_template("index.html", recent=recent)

@main_bp.post("/scrape")
def scrape_submit():
    url = request.form.get("url", "").strip()
    if not url:
        flash("Please enter a URL.", "error")
        return redirect(url_for("main.index"))

    log = ScrapeLog(url=url, status="pending", started_at=_utcnow())
    db.session.add(log)
    db.session.commit()

    try:
        result = scrape_product(url)
        product = Product.query.filter_by(url=url).first()
        if product is None:
            product = Product(url=url)
            db.session.add(product)

        product.domain = result.get("domain")
        product.title = result.get("title")
        product.price_current = result.get("price_current")
        product.currency = result.get("currency")
        product.rating = result.get("rating")
        product.reviews_count = result.get("reviews_count")
        product.availability = result.get("availability")
        product.seller = result.get("seller")
        product.last_scraped_at = _utcnow()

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

        return redirect(url_for("main.dashboard", pid=product.id))
    except Exception as e:
        db.session.rollback()
        log.status = "error"
        log.error_message = str(e)
        log.finished_at = _utcnow()
        db.session.commit()
        flash(f"Scrape failed: {e}", "error")
        return redirect(url_for("main.index"))

@main_bp.get("/dashboard/<int:pid>")
def dashboard(pid):
    product = Product.query.get_or_404(pid)
    return render_template("dashboard.html", product=product)
