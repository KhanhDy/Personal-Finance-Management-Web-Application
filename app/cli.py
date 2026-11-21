"""Lệnh CLI bổ trợ: seed dữ liệu demo và sinh giao dịch định kỳ."""

import random
from datetime import date, timedelta
from decimal import Decimal

import click
from flask import Flask
from flask.cli import with_appcontext
from sqlalchemy import select

from .defaults import seed_default_categories
from .extensions import db
from .models import Budget, Category, RecurringTransaction, Transaction, User
from .recurring_core import generate_due_transactions
from .utils import month_shift

EXPENSE_NOTES = [
    "Ăn trưa",
    "Cà phê",
    "Đi chợ",
    "Xăng xe",
    "Grab",
    "Tiền điện",
    "Tiền nước",
    "Internet",
    "Mua sắm",
    "Xem phim",
    "Thuốc",
    "Sách",
    "Sửa xe",
    "Quà tặng",
]


def _seed_demo_data(user: User, rng: random.Random) -> None:
    """Tạo ~200 giao dịch 3 tháng + ngân sách + 2 mẫu định kỳ."""
    today = date.today()
    categories = list(
        db.session.scalars(select(Category).where(Category.user_id == user.id))
    )
    expense_categories = [item for item in categories if item.type == "expense"]
    income_categories = [item for item in categories if item.type == "income"]

    # Lương 3 tháng gần nhất
    salary_category = next(
        (item for item in income_categories if item.name == "Lương"),
        income_categories[0],
    )
    for months_ago in range(3):
        month_start = month_shift(today, -months_ago)
        occurred_at = month_start.replace(day=5)
        if occurred_at > today:
            continue
        db.session.add(
            Transaction(
                user_id=user.id,
                category_id=salary_category.id,
                type="income",
                amount=Decimal("15000000"),
                note=f"Lương tháng {occurred_at.month:02d}",
                occurred_at=occurred_at,
                payment_method="bank",
            )
        )

    # 210 giao dịch chi tiêu rải trong 90 ngày
    for _ in range(210):
        category = rng.choice(expense_categories)
        occurred_at = today - timedelta(days=rng.randint(0, 89))
        amount = Decimal(rng.randrange(2, 240) * 5000)
        db.session.add(
            Transaction(
                user_id=user.id,
                category_id=category.id,
                type="expense",
                amount=amount,
                note=rng.choice(EXPENSE_NOTES),
                occurred_at=occurred_at,
                payment_method=rng.choice(["cash", "bank", "card", "ewallet"]),
            )
        )

    period = today.strftime("%Y-%m")
    budget_plan = {
        "Ăn uống": Decimal("2500000"),
        "Di chuyển": Decimal("1000000"),
        "Hoá đơn": Decimal("1500000"),
    }
    db.session.add(
        Budget(
            user_id=user.id,
            category_id=None,
            period=period,
            amount_limit=Decimal("8000000"),
        )
    )
    for name, limit in budget_plan.items():
        category = next(
            (item for item in expense_categories if item.name == name), None
        )
        if category is not None:
            db.session.add(
                Budget(
                    user_id=user.id,
                    category_id=category.id,
                    period=period,
                    amount_limit=limit,
                )
            )

    rent = next(
        (item for item in expense_categories if item.name == "Hoá đơn"),
        expense_categories[0],
    )
    db.session.add_all(
        [
            RecurringTransaction(
                user_id=user.id,
                category_id=rent.id,
                type="expense",
                amount=Decimal("4000000"),
                note="Tiền nhà",
                payment_method="bank",
                day_of_month=5,
                start_date=today.replace(day=1),
            ),
            RecurringTransaction(
                user_id=user.id,
                category_id=rent.id,
                type="expense",
                amount=Decimal("250000"),
                note="Internet",
                payment_method="bank",
                day_of_month=10,
                start_date=today.replace(day=1),
            ),
        ]
    )


def register_cli(app: Flask) -> None:
    @app.cli.command("run-recurring")
    @click.option(
        "--user",
        "username",
        default=None,
        help="Chỉ sinh cho một tài khoản; bỏ trống để chạy cho tất cả.",
    )
    @with_appcontext
    def run_recurring(username: str | None) -> None:
        """Sinh giao dịch cho các mẫu định kỳ đã đến hạn."""
        if username:
            user = db.session.scalar(select(User).where(User.username == username))
            if user is None:
                raise click.ClickException(f"User not found: {username!r}.")
            users = [user]
        else:
            users = list(db.session.scalars(select(User)))

        total = 0
        for user in users:
            total += generate_due_transactions(user.id)

        click.echo(
            f"Generated {total} recurring transactions for {len(users)} user(s)."
        )

    @app.cli.command("seed-demo")
    @click.option("--username", default="demo", show_default=True)
    @click.option("--password", default="demo12345", show_default=True)
    @click.option(
        "--reset",
        is_flag=True,
        help="Xoá tài khoản demo cũ (kèm dữ liệu) rồi tạo lại.",
    )
    @with_appcontext
    def seed_demo(username: str, password: str, reset: bool) -> None:
        """Tạo tài khoản demo + dữ liệu mẫu 3 tháng để thuyết trình."""
        existing = db.session.scalar(select(User).where(User.username == username))
        if existing is not None:
            if not reset:
                raise click.ClickException(
                    f"User {username!r} already exists. Use --reset to recreate."
                )
            db.session.delete(existing)
            db.session.commit()

        user = User(username=username, email=f"{username}@example.com")
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        seed_default_categories(user.id)
        db.session.flush()

        _seed_demo_data(user, random.Random(42))
        db.session.commit()

        click.echo(
            f"Demo account: {username} / {password} "
            "(~213 transactions, current-month budgets, 2 recurring rules)."
        )
