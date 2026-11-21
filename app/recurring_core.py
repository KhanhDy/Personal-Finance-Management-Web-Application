"""Sinh giao dịch thật từ các mẫu giao dịch định kỳ.

Cách chống trùng: mỗi mẫu lưu ``last_run`` (ngày đã sinh gần nhất).
Khi mở trang Tổng quan/Định kỳ, các kỳ đến hạn được sinh thêm đúng một lần.
"""

from calendar import monthrange
from datetime import date

from sqlalchemy import select

from .extensions import db
from .models import RecurringTransaction, Transaction
from .utils import next_month


def monthly_occurrence(cursor: date, day_of_month: int) -> date:
    """Ngày sinh trong tháng của ``cursor``, kẹp theo số ngày thực tế."""
    last_day = monthrange(cursor.year, cursor.month)[1]
    return date(cursor.year, cursor.month, min(day_of_month, last_day))


def due_dates(rule: RecurringTransaction, today: date | None = None):
    """Các ngày cần sinh cho mẫu, từ ``last_run`` đến hôm nay."""
    today = today or date.today()
    first = rule.start_date
    cursor = first.replace(day=1)
    current_month = today.replace(day=1)

    while cursor <= current_month:
        if rule.end_date and cursor > rule.end_date.replace(day=1):
            break

        occurrence = monthly_occurrence(cursor, rule.day_of_month)
        if cursor.year == first.year and cursor.month == first.month:
            occurrence = max(occurrence, first)

        if (
            occurrence >= first
            and occurrence <= today
            and (rule.end_date is None or occurrence <= rule.end_date)
            and (rule.last_run is None or occurrence > rule.last_run)
        ):
            yield occurrence

        cursor = next_month(cursor)


def generate_due_transactions(user_id: int, today: date | None = None) -> int:
    """Sinh giao dịch cho mọi mẫu đang bật của user; trả về số giao dịch tạo."""
    today = today or date.today()
    rules = db.session.scalars(
        select(RecurringTransaction).where(
            RecurringTransaction.user_id == user_id,
            RecurringTransaction.is_active.is_(True),
        )
    ).all()

    created = 0
    for rule in rules:
        for occurred_at in due_dates(rule, today):
            db.session.add(
                Transaction(
                    user_id=rule.user_id,
                    category_id=rule.category_id,
                    type=rule.type,
                    amount=rule.amount,
                    note=rule.note,
                    occurred_at=occurred_at,
                    payment_method=rule.payment_method,
                )
            )
            rule.last_run = occurred_at
            created += 1

    if created:
        db.session.commit()
    return created


def next_due_date(rule: RecurringTransaction, today: date | None = None) -> date | None:
    """Ngày sinh kế tiếp (sau hôm nay) để hiển thị; None nếu đã kết thúc/tắt."""
    if not rule.is_active:
        return None

    today = today or date.today()
    start = max(rule.start_date, today)
    cursor = start.replace(day=1)

    for _ in range(36):
        if rule.end_date and cursor > rule.end_date.replace(day=1):
            return None

        occurrence = monthly_occurrence(cursor, rule.day_of_month)
        if cursor.year == rule.start_date.year and cursor.month == rule.start_date.month:
            occurrence = max(occurrence, rule.start_date)

        if (
            occurrence > today
            and (rule.last_run is None or occurrence > rule.last_run)
            and (rule.end_date is None or occurrence <= rule.end_date)
        ):
            return occurrence

        cursor = next_month(cursor)
    return None
