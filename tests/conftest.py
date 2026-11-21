import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Category, User


@pytest.fixture()
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


def _create_user(app, username: str, email: str, password: str) -> int:
    with app.app_context():
        account = User(username=username, email=email)
        account.set_password(password)
        db.session.add(account)
        db.session.commit()
        return account.id


@pytest.fixture()
def user(app):
    """Trả về id để không giữ ORM object ngoài app context."""
    return _create_user(app, "anhpq", "anhpq@example.com", "matkhau123")


@pytest.fixture()
def second_user(app):
    return _create_user(app, "thuha", "thuha@example.com", "matkhau456")


def _create_category(app, user_id, name, type_="expense") -> int:
    with app.app_context():
        category = Category(user_id=user_id, name=name, type=type_)
        db.session.add(category)
        db.session.commit()
        return category.id


@pytest.fixture()
def category(app, user):
    return _create_category(app, user, "Ăn uống")


@pytest.fixture()
def income_category(app, user):
    return _create_category(app, user, "Lương", "income")


@pytest.fixture()
def other_category(app, second_user):
    return _create_category(app, second_user, "Đi chợ")


@pytest.fixture()
def auth_client(client, user):
    response = client.post(
        "/auth/login",
        data={"username": "anhpq", "password": "matkhau123"},
    )
    assert response.status_code == 302
    return client
