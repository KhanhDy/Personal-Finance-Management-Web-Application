"""Truy vấn thống kê dùng chung cho trang báo cáo và API JSON."""

from datetime import date, timedelta

from sqlalchemy import extract, func, select

from .extensions import db
from .models import Category, Transaction
from .utils import next_month


def _scope(user_id, from_date, to_date, type_=None, exclusive_end=False):
    conditions = [Transaction.user_id == user_id]
    if from_date is not None:
        conditions.append(Transaction.occurred_at >= from_date)
    if to_date is not None:
        conditions.append(
            Transaction.occurred_at < to_date
            if exclusive_end
            else Transaction.occurred_at <= to_date
        )
    if type_ in ("income", "expense"):
        conditions.append(Transaction.type == type_)
    return conditions


def totals(user_id, from_date=None, to_date=None):
    """Trả về {income, expense, count} trong khoảng ngày."""
    rows = db.session.execute(
        select(
            Transaction.type,
            func.coalesce(func.sum(Transaction.amount), 0),
            func.count(),
        )
        .where(*_scope(user_id, from_date, to_date))
        .group_by(Transaction.type)
    ).all()

    result = {"income": 0, "expense": 0, "count": 0}
    for type_, amount, count in rows:
        result[type_] = amount
        result["count"] += count
    return result


def by_category(user_id, from_date=None, to_date=None, type_="expense"):
    """Dữ liệu biểu đồ tròn: labels / values / colors."""
    rows = db.session.execute(
        select(
            Category.name,
            Category.color,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Category, Category.id == Transaction.category_id)
        .where(*_scope(user_id, from_date, to_date, type_))
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()

    return {
        "labels": [row[0] for row in rows],
        "values": [float(row[2] or 0) for row in rows],
        "colors": [row[1] for row in rows],
    }


def category_breakdown(user_id, from_date=None, to_date=None, type_="expense"):
    """Bảng tổng hợp theo danh mục, kèm số giao dịch."""
    rows = db.session.execute(
        select(
            Category.id,
            Category.name,
            Category.color,
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Category, Category.id == Transaction.category_id)
        .where(*_scope(user_id, from_date, to_date, type_))
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    return [
        {
            "id": row[0],
            "name": row[1],
            "color": row[2],
            "count": row[3],
            "total": row[4],
        }
        for row in rows
    ]


def monthly_series(user_id, start_month: date, end_month: date):
    """Chuỗi 12 (hoặc N) tháng: labels, income[], expense[]."""
    start_month = start_month.replace(day=1)
    end_month = end_month.replace(day=1)
    end_exclusive = next_month(end_month)

    year = extract("year", Transaction.occurred_at)
    month = extract("month", Transaction.occurred_at)
    rows = db.session.execute(
        select(
            year,
            month,
            Transaction.type,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .where(*_scope(user_id, start_month, end_exclusive, exclusive_end=True))
        .group_by(year, month, Transaction.type)
    ).all()

    income_map, expense_map = {}, {}
    for row_year, row_month, type_, amount in rows:
        label = f"{int(row_year):04d}-{int(row_month):02d}"
        target = income_map if type_ == "income" else expense_map
        target[label] = amount

    labels = []
    cursor = start_month
    while cursor <= end_month:
        labels.append(cursor.strftime("%Y-%m"))
        cursor = next_month(cursor)

    return {
        "labels": labels,
        "income": [float(income_map.get(label, 0)) for label in labels],
        "expense": [float(expense_map.get(label, 0)) for label in labels],
    }


def daily_series(user_id, from_date: date, to_date: date, max_days: int = 31):
    """Chuỗi theo ngày cho biểu đồ đường (tối đa max_days điểm)."""
    if (to_date - from_date).days + 1 > max_days:
        from_date = to_date - timedelta(days=max_days - 1)

    rows = db.session.execute(
        select(
            Transaction.occurred_at,
            Transaction.type,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .where(*_scope(user_id, from_date, to_date))
        .group_by(Transaction.occurred_at, Transaction.type)
        .order_by(Transaction.occurred_at)
    ).all()

    income_map, expense_map = {}, {}
    for occurred_at, type_, amount in rows:
        target = income_map if type_ == "income" else expense_map
        target[occurred_at] = amount

    labels, income, expense = [], [], []
    day = from_date
    while day <= to_date:
        labels.append(day.strftime("%d/%m"))
        income.append(float(income_map.get(day, 0)))
        expense.append(float(expense_map.get(day, 0)))
        day += timedelta(days=1)

    return {"labels": labels, "income": income, "expense": expense}


def spending_by_category(user_id, start: date, end_exclusive: date):
    """Tổng chi theo danh mục cho kỳ ngân sách; tránh N+1 query."""
    rows = db.session.execute(
        select(
            Transaction.category_id,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .where(*_scope(user_id, start, end_exclusive, type_="expense", exclusive_end=True))
        .group_by(Transaction.category_id)
    ).all()
    return {row[0]: row[1] for row in rows}
