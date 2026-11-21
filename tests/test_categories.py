from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.extensions import db
from app.models import Category, Transaction


def category_payload(**overrides):
    data = {
        "name": "Cà phê",
        "type": "expense",
        "icon": "bi-cup-hot",
        "color": "#e8590c",
    }
    data.update(overrides)
    return data


def get_category(app, category_id):
    with app.app_context():
        return db.session.get(Category, category_id)


def count_categories(app, user_id):
    with app.app_context():
        return db.session.scalar(
            select(func.count()).select_from(Category).where(Category.user_id == user_id)
        )


def test_list_requires_login(client):
    assert client.get("/categories").status_code == 302


def test_registration_seeds_default_categories(client, app):
    response = client.post(
        "/auth/register",
        data={
            "username": "seeduser",
            "email": "seeduser@example.com",
            "password": "matkhau123",
            "confirm_password": "matkhau123",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        from app.models import User

        seeded = db.session.scalar(select(User).where(User.username == "seeduser"))
        total = db.session.scalar(
            select(func.count()).select_from(Category).where(Category.user_id == seeded.id)
        )
        income = db.session.scalar(
            select(func.count())
            .select_from(Category)
            .where(Category.user_id == seeded.id, Category.type == "income")
        )
        assert total == 11
        assert income == 3


def test_create_category(auth_client, app, user):
    response = auth_client.post("/categories/new", data=category_payload())
    assert response.status_code == 302
    assert response.headers["Location"] == "/categories"

    with app.app_context():
        created = db.session.scalar(select(Category).where(Category.name == "Cà phê"))
        assert created is not None
        assert created.user_id == user
        assert created.icon == "bi-cup-hot"

    assert "Đã thêm danh mục" in auth_client.get("/categories").get_data(as_text=True)


def test_duplicate_category_rejected(auth_client, app, user, category):
    response = auth_client.post(
        "/categories/new", data=category_payload(name="ăn uống")
    )
    assert "đã tồn tại" in response.get_data(as_text=True)
    assert count_categories(app, user) == 1


def test_edit_own_category(auth_client, app, category):
    response = auth_client.post(
        f"/categories/{category}/edit",
        data=category_payload(name="Ăn ngoài", type="expense", icon="bi-cart", color="#d6336c"),
    )
    assert response.status_code == 302

    updated = get_category(app, category)
    assert updated.name == "Ăn ngoài"
    assert updated.icon == "bi-cart"
    assert updated.color == "#d6336c"


def test_cannot_edit_other_users_category(auth_client, other_category):
    assert auth_client.get(f"/categories/{other_category}/edit").status_code == 404
    assert (
        auth_client.post(
            f"/categories/{other_category}/edit", data=category_payload()
        ).status_code
        == 404
    )


def test_system_category_is_visible_but_read_only(auth_client, app):
    with app.app_context():
        system_category = Category(user_id=None, name="Hệ thống", type="expense")
        db.session.add(system_category)
        db.session.commit()
        system_id = system_category.id

    html = auth_client.get("/categories").get_data(as_text=True)
    assert "Hệ thống" in html
    assert auth_client.get(f"/categories/{system_id}/edit").status_code == 404
    assert auth_client.post(f"/categories/{system_id}/delete").status_code == 404


def test_delete_empty_category(auth_client, app, category):
    response = auth_client.post(f"/categories/{category}/delete")
    assert response.status_code == 302
    assert get_category(app, category) is None


def test_cannot_delete_category_with_transactions(auth_client, app, user, category):
    with app.app_context():
        db.session.add(
            Transaction(
                user_id=user,
                category_id=category,
                type="expense",
                amount=Decimal("50000.00"),
                occurred_at=date(2026, 11, 21),
            )
        )
        db.session.commit()

    response = auth_client.post(
        f"/categories/{category}/delete", follow_redirects=True
    )
    assert "Không thể xoá" in response.get_data(as_text=True)
    assert get_category(app, category) is not None


def test_cannot_delete_other_users_category(auth_client, other_category):
    assert auth_client.post(f"/categories/{other_category}/delete").status_code == 404


def test_category_edit_duplicate_name_rejected(auth_client, app, user):
    with app.app_context():
        first = Category(user_id=user, name="Giải trí", type="expense")
        second = Category(user_id=user, name="Du lịch", type="expense")
        db.session.add_all([first, second])
        db.session.commit()
        second_id = second.id

    response = auth_client.post(
        f"/categories/{second_id}/edit", data=category_payload(name="Giải trí")
    )
    assert "đã tồn tại" in response.get_data(as_text=True)
    assert get_category(app, second_id).name == "Du lịch"
