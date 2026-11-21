"""Kiểm thử các lệnh CLI: seed-demo và run-recurring."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.extensions import db
from app.models import Budget, Category, RecurringTransaction, Transaction, User


def _count(app, model, user_id=None) -> int:
    with app.app_context():
        statement = select(func.count()).select_from(model)
        if user_id is not None:
            statement = statement.where(model.user_id == user_id)
        return db.session.scalar(statement)


def _add_rule(app, user_id: int, category_id: int, note: str) -> None:
    with app.app_context():
        db.session.add(
            RecurringTransaction(
                user_id=user_id,
                category_id=category_id,
                type="expense",
                amount=Decimal("100000"),
                note=note,
                payment_method="bank",
                day_of_month=1,
                start_date=date.today().replace(day=1),
            )
        )
        db.session.commit()


def test_seed_demo_creates_account_and_full_data(app):
    runner = app.test_cli_runner()

    result = runner.invoke(args=["seed-demo"])

    assert result.exit_code == 0, result.output
    assert "Demo account: demo / demo12345" in result.output

    with app.app_context():
        demo = db.session.scalar(select(User).where(User.username == "demo"))
        assert demo is not None
        assert demo.check_password("demo12345")

    assert _count(app, Category, demo.id) == 11
    transaction_count = _count(app, Transaction, demo.id)
    assert 210 <= transaction_count <= 213  # 210 chi + 2–3 kỳ lương
    assert _count(app, Budget, demo.id) == 4
    assert _count(app, RecurringTransaction, demo.id) == 2


def test_seed_demo_accepts_custom_credentials(app):
    result = app.test_cli_runner().invoke(
        args=["seed-demo", "--username", "demo2", "--password", "matkhau999"]
    )

    assert result.exit_code == 0, result.output
    with app.app_context():
        account = db.session.scalar(select(User).where(User.username == "demo2"))
        assert account is not None
        assert account.check_password("matkhau999")


def test_seed_demo_rejects_existing_user(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0

    result = runner.invoke(args=["seed-demo"])

    assert result.exit_code != 0
    assert "already exists" in result.output
    assert "Use --reset" in result.output


def test_seed_demo_reset_recreates_account_without_duplicates(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    with app.app_context():
        demo = db.session.scalar(select(User).where(User.username == "demo"))
        demo.email = "old-demo@example.com"
        db.session.commit()

    result = runner.invoke(args=["seed-demo", "--reset"])

    assert result.exit_code == 0, result.output
    with app.app_context():
        accounts = db.session.scalars(select(User).where(User.username == "demo")).all()
        assert len(accounts) == 1
        assert accounts[0].email == "demo@example.com"  # bản cũ đã bị thay thế
    assert 210 <= _count(app, Transaction, accounts[0].id) <= 213


def test_run_recurring_for_every_user(app, user, second_user, category, other_category):
    _add_rule(app, user, category, "Tiền nhà A")
    _add_rule(app, second_user, other_category, "Tiền nhà B")

    result = app.test_cli_runner().invoke(args=["run-recurring"])

    assert result.exit_code == 0, result.output
    assert "Generated 2 recurring transactions for 2 user(s)." in result.output
    assert _count(app, Transaction, user) == 1
    assert _count(app, Transaction, second_user) == 1


def test_run_recurring_is_idempotent(app, user, category):
    _add_rule(app, user, category, "Internet")
    runner = app.test_cli_runner()

    assert runner.invoke(args=["run-recurring", "--user", "anhpq"]).exit_code == 0
    result = runner.invoke(args=["run-recurring", "--user", "anhpq"])

    assert result.exit_code == 0, result.output
    assert "Generated 0 recurring transactions" in result.output
    assert _count(app, Transaction, user) == 1


def test_run_recurring_rejects_unknown_user(app):
    result = app.test_cli_runner().invoke(
        args=["run-recurring", "--user", "khong-ton-tai"]
    )

    assert result.exit_code != 0
    assert "User not found" in result.output
