import os

import pytest

from careslot import create_app, db

TEST_DB = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://careslot:careslot@localhost:5432/careslot_test",
)


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": TEST_DB})
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
