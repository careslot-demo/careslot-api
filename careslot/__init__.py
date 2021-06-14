from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if overrides:
        app.config.update(overrides)

    db.init_app(app)

    from careslot.routes import bp
    app.register_blueprint(bp)

    # no migrations yet, just make sure the tables exist
    with app.app_context():
        db.create_all()

    return app
