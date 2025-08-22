from flask import Flask
from .config import Config
from .extensions import db, migrate
from .blueprints.api import api_bp
from .blueprints.main import main_bp

def create_app():
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(Config)

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Register blueprints
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(main_bp)

    # Ensure tables exist in dev (migrations recommended for prod)
    with app.app_context():
        db.create_all()

    return app
