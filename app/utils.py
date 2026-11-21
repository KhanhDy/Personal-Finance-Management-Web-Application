"""Hàm dùng chung: định dạng tiền, ngày, kỳ tháng."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def vnd(value) -> str:
    """Định dạng tiền Việt Nam: 1250000 -> '1.250.000 ₫'."""
    if value is None or value == "":
        return "0 ₫"
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return "0 ₫"

    negative = amount < 0
    amount = abs(amount).quantize(Decimal("1"))
    text = f"{amount:,.0f}".replace(",", ".")
    return f"{'-' if negative else ''}{text} ₫"


def parse_date(value: str | None) -> date | None:
    """Chuỗi yyyy-mm-dd -> date; trả None nếu rỗng hoặc sai định dạng."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def next_month(day: date) -> date:
    """Ngày đầu tiên của tháng kế tiếp."""
    if day.month == 12:
        return date(day.year + 1, 1, 1)
    return date(day.year, day.month + 1, 1)


def parse_period(period: str | None) -> tuple[date, date] | None:
    """Chuỗi 'YYYY-MM' -> (đầu tháng, đầu tháng kế tiếp). None nếu sai."""
    if not period:
        return None
    try:
        year_text, month_text = period.split("-")
        start = date(int(year_text), int(month_text), 1)
    except (ValueError, TypeError):
        return None
    return start, next_month(start)


def current_period() -> str:
    return date.today().strftime("%Y-%m")


def month_shift(day: date, months: int) -> date:
    """Dịch ngày về đầu tháng rồi cộng/trừ số tháng."""
    year = day.year
    month = day.month + months
    while month <= 0:
        month += 12
        year -= 1
    while month > 12:
        month -= 12
        year += 1
    return date(year, month, 1)


def month_label(day: date) -> str:
    return day.strftime("%Y-%m")
