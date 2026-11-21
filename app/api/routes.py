"""API JSON cung cấp dữ liệu cho biểu đồ Chart.js."""

from datetime import date, timedelta

from flask import jsonify, request
from flask_login import current_user, login_required

from ..stats import by_category, daily_series, monthly_series
from ..utils import month_shift, parse_date
from . import bp


@bp.get("/stats/by-category")
@login_required
def stats_by_category():
    type_ = request.args.get("type", "expense")
    if type_ not in ("income", "expense"):
        type_ = "expense"
    data = by_category(
        current_user.id,
        parse_date(request.args.get("from")),
        parse_date(request.args.get("to")),
        type_,
    )
    return jsonify(data)


@bp.get("/stats/monthly")
@login_required
def stats_monthly():
    year = request.args.get("year", type=int)
    if year and 2000 <= year <= 2100:
        start_month = date(year, 1, 1)
        end_month = date(year, 12, 1)
    else:
        end_month = (parse_date(request.args.get("to")) or date.today()).replace(day=1)
        start_month = month_shift(end_month, -11)

    return jsonify(monthly_series(current_user.id, start_month, end_month))


@bp.get("/stats/daily")
@login_required
def stats_daily():
    to_date = parse_date(request.args.get("to")) or date.today()
    from_date = parse_date(request.args.get("from")) or (to_date - timedelta(days=29))
    if from_date > to_date:
        from_date, to_date = to_date, from_date

    return jsonify(daily_series(current_user.id, from_date, to_date))
