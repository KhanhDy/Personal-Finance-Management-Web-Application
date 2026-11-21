"""Dashboard: tổng quan tháng hiện tại của người dùng."""

from datetime import date, timedelta
from decimal import Decimal

from flask import render_template
from flask_login import current_user, login_required
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, Transaction
from ..recurring_core import generate_due_transactions
from . import bp


@bp.get("/")
@login_required
def index():
    generate_due_transactions(current_user.id)
    today = date.today()
    month_start = today.replace(day=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)

    scope = [
        Transaction.user_id == current_user.id,
        Transaction.occurred_at >= month_start,
        Transaction.occurred_at < next_month,
    ]

    totals = dict(
        db.session.execute(
            select(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0))
            .where(*scope)
            .group_by(Transaction.type)
        ).all()
    )
    income = totals.get("income", Decimal("0"))
    expense = totals.get("expense", Decimal("0"))
    transaction_count = db.session.scalar(
        select(func.count()).select_from(Transaction).where(*scope)
    )

    top_categories = db.session.execute(
        select(Category.name, Category.color, Category.icon, func.sum(Transaction.amount))
        .join(Transaction, Transaction.category_id == Category.id)
        .where(*scope, Transaction.type == "expense")
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
        .limit(5)
    ).all()

    recent_transactions = db.session.scalars(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .options(joinedload(Transaction.category))
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
        .limit(5)
    ).all()

    return render_template(
        "main/dashboard.html",
        today=today,
        month_label=today.strftime("%m/%Y"),
        income=income,
        expense=expense,
        balance=income - expense,
        transaction_count=transaction_count or 0,
        top_categories=top_categories,
        recent_transactions=recent_transactions,
    )
