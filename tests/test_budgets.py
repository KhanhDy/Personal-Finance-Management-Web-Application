from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.extensions import db
from app.models import Budget, Transaction


def budget_payload(category_id, **overrides):
    data = {
        "category_id": str(category_id),
        "period": "2026-11",
        "amount_limit": "3000000",
    }
    data.update(overrides)
    return data


def create_budget(app, user_id, category_id, period="2026-11", limit="1000000"):
    with app.app_context():
        budget = Budget(
            user_id=user_id,
            category_id=category_id,
            period=period,
            amount_limit=Decimal(limit),
        )
        db.session.add(budget)
        db.session.commit()
        return budget.id


def get_budget(app, budget_id):
    with app.app_context():
        return db.session.get(Budget, budget_id)


def add_expense(app, user_id, category_id, amount, occurred_at=date(2026, 11, 15)):
    with app.app_context():
        db.session.add(
            Transaction(
                user_id=user_id,
                category_id=category_id,
                type="expense",
                amount=Decimal(str(amount)),
                occurred_at=occurred_at,
            )
        )
        db.session.commit()


def test_budgets_require_login(client):
    assert client.get("/budgets").status_code == 302
    assert client.get("/budgets/new").status_code == 302


def test_create_category_budget(auth_client, app, user, category):
    response = auth_client.post("/budgets/new", data=budget_payload(category))
    assert response.status_code == 302
    assert "/budgets?period=2026-11" in response.headers["Location"]

    with app.app_context():
        budget = db.session.scalar(select(Budget))
        assert budget.user_id == user
        assert budget.category_id == category
        assert budget.amount_limit == Decimal("3000000.00")

    html = auth_client.get("/budgets?period=2026-11").get_data(as_text=True)
    assert "Đã đặt ngân sách" in html
    assert "3.000.000 ₫" in html


def test_create_overall_budget(auth_client, app, user):
    response = auth_client.post("/budgets/new", data=budget_payload(0, amount_limit="8000000"))
    assert response.status_code == 302

    with app.app_context():
        budget = db.session.scalar(select(Budget))
        assert budget.category_id is None
    assert "Ngân sách tổng" in auth_client.get("/budgets?period=2026-11").get_data(as_text=True)


def test_duplicate_budget_rejected(auth_client, app, user, category):
    create_budget(app, user, category)
    response = auth_client.post("/budgets/new", data=budget_payload(category))
    assert response.status_code == 200
    assert "Đã có ngân sách" in response.get_data(as_text=True)


def test_budget_amount_must_be_positive(auth_client, category):
    response = auth_client.post(
        "/budgets/new", data=budget_payload(category, amount_limit="0")
    )
    assert "Hạn mức phải lớn hơn 0" in response.get_data(as_text=True)


def test_budget_period_must_be_valid(auth_client, category):
    response = auth_client.post(
        "/budgets/new", data=budget_payload(category, period="2026-13")
    )
    assert "YYYY-MM" in response.get_data(as_text=True)


def test_budget_rejects_other_users_category(auth_client, app, other_category):
    response = auth_client.post(
        "/budgets/new", data=budget_payload(other_category)
    )
    assert response.status_code == 200
    with app.app_context():
        assert db.session.scalar(select(Budget)) is None


def test_edit_own_budget(auth_client, app, user, category):
    budget_id = create_budget(app, user, category)
    response = auth_client.post(
        f"/budgets/{budget_id}/edit", data=budget_payload(category, amount_limit="5000000")
    )
    assert response.status_code == 302
    assert get_budget(app, budget_id).amount_limit == Decimal("5000000.00")


def test_edit_other_users_budget_returns_404(auth_client, app, second_user, other_category):
    budget_id = create_budget(app, second_user, other_category)
    assert auth_client.get(f"/budgets/{budget_id}/edit").status_code == 404


def test_delete_budget(auth_client, app, user, category):
    budget_id = create_budget(app, user, category)
    response = auth_client.post(f"/budgets/{budget_id}/delete")
    assert response.status_code == 302
    assert get_budget(app, budget_id) is None


def test_delete_other_users_budget_returns_404(auth_client, app, second_user, other_category):
    budget_id = create_budget(app, second_user, other_category)
    assert auth_client.post(f"/budgets/{budget_id}/delete").status_code == 404


def test_progress_and_warning_at_80_percent(auth_client, app, user, category):
    create_budget(app, user, category, limit="1000000")
    add_expense(app, user, category, "850000")

    html = auth_client.get("/budgets?period=2026-11").get_data(as_text=True)
    assert "850.000 ₫" in html
    assert "85%" in html
    assert "sắp vượt" in html
    assert "đã dùng từ 80% trở lên" in html


def test_progress_flags_over_budget(auth_client, app, user, category):
    create_budget(app, user, category, limit="1000000")
    add_expense(app, user, category, "1200000")

    html = auth_client.get("/budgets?period=2026-11").get_data(as_text=True)
    assert "đã vượt hạn mức" in html
    assert "-200.000 ₫" in html


def test_overall_budget_uses_all_expenses(
    auth_client, app, user, category, income_category
):
    create_budget(app, user, None, limit="2000000")
    add_expense(app, user, category, "300000")
    with app.app_context():
        db.session.add(
            Transaction(
                user_id=user,
                category_id=income_category,
                type="income",
                amount=Decimal("5000000"),
                occurred_at=date(2026, 11, 15),
            )
        )
        db.session.commit()

    html = auth_client.get("/budgets?period=2026-11").get_data(as_text=True)
    assert "15%" in html
    assert "300.000 ₫" in html
