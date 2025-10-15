import os
from datetime import timedelta
from flask import Flask
from .extensions import db, migrate, cors


def create_app() -> Flask:
    app = Flask(__name__)

    db_url = os.getenv("DATABASE_URL", "sqlite:///app.db")

    app.config.update(
        SQLALCHEMY_DATABASE_URI=db_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_SORT_KEYS=False,
        PROPAGATE_EXCEPTIONS=True,
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-secret"),
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    )

    cors.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models to register metadata with SQLAlchemy
    from . import models  # noqa: F401

    # Register blueprints
    from .lessons.routes import bp as lessons_bp
    from .assignments.routes import bp as assignments_bp
    from .submissions.routes import bp as submissions_bp

    app.register_blueprint(lessons_bp, url_prefix="/api/v1")
    app.register_blueprint(assignments_bp, url_prefix="/api/v1")
    app.register_blueprint(submissions_bp, url_prefix="/api/v1")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # Simple CLI to create tables without Alembic when prototyping
    @app.cli.command("create-db")
    def create_db():
        """Create all tables based on SQLAlchemy models."""
        with app.app_context():
            db.create_all()
            print("Database tables created")

    return app
