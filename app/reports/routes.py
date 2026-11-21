"""Báo cáo thu chi: tổng hợp, biểu đồ và xuất Excel."""

from datetime import date
from io import BytesIO

from flask import render_template, request, send_file, url_for
from flask_login import current_user, login_required
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Transaction
from ..stats import category_breakdown, monthly_series, totals
from ..utils import month_shift, parse_date
from . import bp

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
VND_FORMAT = '#,##0 "₫"'
PERCENT_FORMAT = '0.00"%"'


def resolve_range():
    """Khoảng ngày từ query string, mặc định tháng hiện tại."""
    today = date.today()
    from_date = parse_date(request.args.get("from")) or today.replace(day=1)
    to_date = parse_date(request.args.get("to")) or today
    if from_date > to_date:
        from_date, to_date = to_date, from_date
    return from_date, to_date


def report_data(from_date: date, to_date: date):
    summary = totals(current_user.id, from_date, to_date)
    rows = category_breakdown(current_user.id, from_date, to_date)
    expense_total = summary["expense"] or 0
    for row in rows:
        row["share"] = (
            float(row["total"] / expense_total * 100) if expense_total else 0.0
        )

    summary["balance"] = summary["income"] - summary["expense"]
    summary["saving_rate"] = (
        float(summary["balance"] / summary["income"] * 100) if summary["income"] else 0.0
    )
    return summary, rows


@bp.get("")
@login_required
def index():
    from_date, to_date = resolve_range()
    summary, rows = report_data(from_date, to_date)
    monthly = monthly_series(
        current_user.id,
        month_shift(to_date.replace(day=1), -11),
        to_date.replace(day=1),
    )

    params = {"from": from_date.isoformat(), "to": to_date.isoformat()}
    api_urls = {
        "by_category": url_for("api.stats_by_category", **params),
        "monthly": url_for("api.stats_monthly", **{"to": params["to"]}),
        "daily": url_for("api.stats_daily", **params),
    }
    export_url = url_for("reports.export_xlsx", **params)

    return render_template(
        "reports/index.html",
        from_date=from_date,
        to_date=to_date,
        summary=summary,
        rows=rows,
        monthly=monthly,
        api_urls=api_urls,
        export_url=export_url,
    )


@bp.get("/export.xlsx")
@login_required
def export_xlsx():
    from_date, to_date = resolve_range()
    summary, rows = report_data(from_date, to_date)

    transactions = db.session.scalars(
        select(Transaction)
        .where(
            Transaction.user_id == current_user.id,
            Transaction.occurred_at >= from_date,
            Transaction.occurred_at <= to_date,
        )
        .options(joinedload(Transaction.category))
        .order_by(Transaction.occurred_at, Transaction.id)
    ).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Bao cao"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2F6FED")
    bold = Font(bold=True)

    sheet["A1"] = "BÁO CÁO THU CHI"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Từ {from_date.strftime('%d/%m/%Y')} đến {to_date.strftime('%d/%m/%Y')}"
    sheet["A3"] = f"Người dùng: {current_user.username}"

    sheet["A5"] = "Tổng thu"
    sheet["B5"] = float(summary["income"])
    sheet["A6"] = "Tổng chi"
    sheet["B6"] = float(summary["expense"])
    sheet["A7"] = "Chênh lệch"
    sheet["B7"] = float(summary["balance"])
    for cell in ("A5", "A6", "A7"):
        sheet[cell].font = bold
    for cell in ("B5", "B6", "B7"):
        sheet[cell].number_format = VND_FORMAT

    start_row = 9
    headers = ["Danh mục", "Số giao dịch", "Tổng tiền", "Tỷ trọng (%)"]
    for column, title in enumerate(headers, start=1):
        cell = sheet.cell(row=start_row, column=column, value=title)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for offset, row in enumerate(rows, start=1):
        sheet.cell(row=start_row + offset, column=1, value=row["name"])
        sheet.cell(row=start_row + offset, column=2, value=row["count"])
        total_cell = sheet.cell(
            row=start_row + offset, column=3, value=float(row["total"])
        )
        total_cell.number_format = VND_FORMAT
        share_cell = sheet.cell(
            row=start_row + offset, column=4, value=round(row["share"], 2)
        )
        share_cell.number_format = PERCENT_FORMAT

    detail_row = start_row + len(rows) + 3
    detail_headers = ["Ngày", "Danh mục", "Loại", "Phương thức", "Ghi chú", "Số tiền"]
    for column, title in enumerate(detail_headers, start=1):
        cell = sheet.cell(row=detail_row, column=column, value=title)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for offset, transaction in enumerate(transactions, start=1):
        sheet.cell(
            row=detail_row + offset,
            column=1,
            value=transaction.occurred_at.strftime("%d/%m/%Y"),
        )
        sheet.cell(row=detail_row + offset, column=2, value=transaction.category.name)
        sheet.cell(
            row=detail_row + offset,
            column=3,
            value="Thu" if transaction.type == "income" else "Chi",
        )
        sheet.cell(row=detail_row + offset, column=4, value=transaction.payment_method)
        sheet.cell(row=detail_row + offset, column=5, value=transaction.note or "")
        amount_cell = sheet.cell(
            row=detail_row + offset, column=6, value=float(transaction.amount)
        )
        amount_cell.number_format = VND_FORMAT

    widths = [22, 14, 16, 14, 36, 16]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"bao-cao-{from_date.isoformat()}-{to_date.isoformat()}.xlsx",
        mimetype=XLSX_MIME,
    )
