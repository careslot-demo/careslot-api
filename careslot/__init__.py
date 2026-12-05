from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from config import DEPLOYED_ENVS

db = SQLAlchemy()


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if overrides:
        app.config.update(overrides)

    # Fail fast instead of running with a missing or default secret.
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("DATABASE_URL is not set")
    if not app.config["SECRET_KEY"]:
        if app.config["APP_ENV"] in DEPLOYED_ENVS:
            raise RuntimeError("SECRET_KEY must be set in staging and production")
        app.config["SECRET_KEY"] = "dev-only-not-a-secret"

    db.init_app(app)

    from careslot.routes import bp
    app.register_blueprint(bp)

    # no migrations yet, just make sure the tables exist
    with app.app_context():
        db.create_all()
        # gunicorn --preload forks workers after this; don't hand them an open connection
        db.engine.dispose()

    return app
