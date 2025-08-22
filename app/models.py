from .extensions import db
from datetime import datetime, timezone

def utcnow():
    return datetime.now(timezone.utc)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(2048), unique=True, nullable=False)
    domain = db.Column(db.String(255))
    title = db.Column(db.String(512))
    price_current = db.Column(db.Float)
    currency = db.Column(db.String(16))
    rating = db.Column(db.Float)
    reviews_count = db.Column(db.Integer)
    availability = db.Column(db.String(255))
    seller = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    last_scraped_at = db.Column(db.DateTime)

    price_history = db.relationship(
        "PriceHistory",
        backref="product",
        lazy=True,
        cascade="all, delete-orphan"
    )

class PriceHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    price = db.Column(db.Float)
    currency = db.Column(db.String(16))
    scraped_at = db.Column(db.DateTime, default=utcnow)

class ScrapeLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(2048), nullable=False)
    status = db.Column(db.String(32), default="pending")  # pending|success|error
    error_message = db.Column(db.Text)
    started_at = db.Column(db.DateTime, default=utcnow)
    finished_at = db.Column(db.DateTime)
