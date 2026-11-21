from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy import func, select

from app.extensions import db
from app.models import RecurringTransaction, Transaction
from app.recurring_core import (
    due_dates,
    generate_due_transactions,
    monthly_occurrence,
    next_due_date,
)


def add_rule(
    app,
    user_id,
    category_id,
    *,
    start_date,
    day_of_month=15,
    end_date=None,
    is_active=True,
    last_run=None,
):
    with app.app_context():
        rule = RecurringTransaction(
            user_id=user_id,
            category_id=category_id,
            type="expense",
            amount=Decimal("1000000"),
            note="Tiền nhà",
            payment_method="bank",
            day_of_month=day_of_month,
            start_date=start_date,
            end_date=end_date,
            is_active=is_active,
            last_run=last_run,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.id


def count_transactions(app, user_id=None):
    with app.app_context():
        stmt = select(func.count()).select_from(Transaction)
        if user_id is not None:
            stmt = stmt.where(Transaction.user_id == user_id)
        return db.session.scalar(stmt)


def form_payload(category_id, today, **overrides):
    data = {
        "type": "expense",
        "amount": "1500000",
        "category_id": str(category_id),
        "day_of_month": str(min(today.day, 28)),
        "start_date": today.isoformat(),
        "payment_method": "bank",
        "note": "Internet",
        "is_active": "y",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------- unit helpers


def test_monthly_occurrence_clamps_to_month_length():
    assert monthly_occurrence(date(2026, 2, 1), 31) == date(2026, 2, 28)
    assert monthly_occurrence(date(2024, 2, 1), 29) == date(2024, 2, 29)


def test_due_dates_respects_last_run_and_end_date():
    rule = SimpleNamespace(
        start_date=date(2026, 9, 10),
        end_date=date(2026, 10, 31),
        day_of_month=15,
        last_run=None,
    )
    assert list(due_dates(rule, date(2026, 11, 21))) == [
        date(2026, 9, 15),
        date(2026, 10, 15),
    ]

    rule.last_run = date(2026, 9, 15)
    assert list(due_dates(rule, date(2026, 11, 21))) == [date(2026, 10, 15)]


def test_next_due_date_skips_current_generated_period():
    rule = SimpleNamespace(
        start_date=date(2026, 9, 10),
        end_date=None,
        day_of_month=15,
        last_run=date(2026, 11, 15),
        is_active=True,
    )
    assert next_due_date(rule, date(2026, 11, 21)) == date(2026, 12, 15)

    rule.is_active = False
    assert next_due_date(rule, date(2026, 11, 21)) is None


# ---------------------------------------------------------------- generation


def test_generate_due_transactions_once_per_period(app, user, category):
    add_rule(app, user, category, start_date=date(2026, 9, 10))
    today = date(2026, 11, 21)

    with app.app_context():
        assert generate_due_transactions(user, today) == 3
        assert generate_due_transactions(user, today) == 0
    assert count_transactions(app, user) == 3

    with app.app_context():
        rows = list(
            db.session.scalars(
                select(Transaction).order_by(Transaction.occurred_at)
            )
        )
        assert [row.occurred_at for row in rows] == [
            date(2026, 9, 15),
            date(2026, 10, 15),
            date(2026, 11, 15),
        ]
        assert all(row.amount == Decimal("1000000.00") for row in rows)


def test_inactive_rules_are_not_generated(app, user, category):
    add_rule(
        app, user, category, start_date=date(2026, 9, 10), is_active=False
    )
    with app.app_context():
        assert generate_due_transactions(user, date(2026, 11, 21)) == 0
    assert count_transactions(app, user) == 0


def test_generation_is_isolated_between_users(app, user, second_user, category, other_category):
    add_rule(app, user, category, start_date=date(2026, 11, 1), day_of_month=2)
    add_rule(
        app, second_user, other_category, start_date=date(2026, 11, 1), day_of_month=2
    )

    with app.app_context():
        generate_due_transactions(user, date(2026, 11, 21))

    assert count_transactions(app, user) == 1
    assert count_transactions(app, second_user) == 0


# ---------------------------------------------------------------- routes


def test_recurring_pages_require_login(client):
    assert client.get("/recurring").status_code == 302
    assert client.get("/recurring/new").status_code == 302


def test_create_rule_generates_due_transaction(auth_client, app, category):
    today = date.today()
    response = auth_client.post(
        "/recurring/new", data=form_payload(category, today)
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/recurring"

    with app.app_context():
        rule = db.session.scalar(select(RecurringTransaction))
        assert rule is not None
        assert rule.note == "Internet"
        assert rule.last_run == today
        assert rule.day_of_month == min(today.day, 28)

    assert count_transactions(app) == 1

    page = auth_client.get("/recurring").get_data(as_text=True)
    assert "Internet" in page
    assert count_transactions(app) == 1  # mở lại trang không sinh trùng


def test_create_rule_rejects_other_users_category(auth_client, app, other_category):
    response = auth_client.post(
        "/recurring/new",
        data=form_payload(other_category, date.today()),
    )
    assert response.status_code == 200
    assert "Danh mục không hợp lệ" in response.get_data(as_text=True)

    with app.app_context():
        count = db.session.scalar(
            select(func.count()).select_from(RecurringTransaction)
        )
    assert count == 0


def test_run_now_route(app, auth_client, user, category):
    add_rule(app, user, category, start_date=date(2026, 11, 1), day_of_month=2)
    response = auth_client.post("/recurring/run")
    assert response.status_code == 302
    assert count_transactions(app, user) == 1


def test_cannot_edit_or_delete_other_users_rule(
    auth_client, app, second_user, other_category
):
    rule_id = add_rule(
        app, second_user, other_category, start_date=date(2026, 11, 1)
    )
    assert auth_client.get(f"/recurring/{rule_id}/edit").status_code == 404
    assert auth_client.post(f"/recurring/{rule_id}/delete").status_code == 404

    with app.app_context():
        assert db.session.get(RecurringTransaction, rule_id) is not None


def test_cli_run_recurring(app, user, category):
    add_rule(app, user, category, start_date=date(2026, 11, 1), day_of_month=2)
    result = app.test_cli_runner().invoke(
        args=["run-recurring", "--user", "anhpq"]
    )
    assert result.exit_code == 0
    assert "Generated 1 recurring transactions" in result.output
