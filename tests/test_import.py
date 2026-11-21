from datetime import date
from decimal import Decimal
from io import BytesIO

from sqlalchemy import func, select

from app.extensions import db
from app.models import Transaction
from app.transactions.importer import parse_amount, parse_date, parse_payment


def upload_csv(client, text: str, filename: str = "giao-dich.csv"):
    return client.post(
        "/transactions/import",
        data={"file": (BytesIO(text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )


def transactions(app):
    with app.app_context():
        return list(
            db.session.scalars(select(Transaction).order_by(Transaction.occurred_at))
        )


# ---------------------------------------------------------------- parser helpers


def test_parse_amount_accepts_vietnamese_formats():
    assert parse_amount("1.250.000") == Decimal("1250000.00")
    assert parse_amount("1,250,000") == Decimal("1250000.00")
    assert parse_amount("50000,50") == Decimal("50000.50")
    assert parse_amount("50.000 đ") == Decimal("50000.00")


def test_parse_amount_rejects_invalid_values():
    for value in ("", "abc", "0", "-1000"):
        try:
            parse_amount(value)
        except ValueError:
            continue
        raise AssertionError(f"{value!r} phải bị từ chối")


def test_parse_date_and_payment_aliases():
    assert parse_date("01/11/2026") == date(2026, 11, 1)
    assert parse_date("2026-11-01") == date(2026, 11, 1)
    assert parse_payment("Chuyển khoản") == "bank"
    assert parse_payment("") == "cash"


# ---------------------------------------------------------------- routes


def test_import_page_and_template_require_login(client):
    assert client.get("/transactions/import").status_code == 302
    assert client.get("/transactions/import/template.csv").status_code == 302


def test_import_page_renders(auth_client):
    response = auth_client.get("/transactions/import")
    assert response.status_code == 200
    assert "Nhập giao dịch từ CSV" in response.get_data(as_text=True)
    assert "Tải tệp mẫu" in response.get_data(as_text=True)


def test_import_template_download(auth_client):
    response = auth_client.get("/transactions/import/template.csv")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "Danh mục" in response.get_data(as_text=True)
    assert "attachment" in response.headers["Content-Disposition"]


def test_import_valid_rows_and_report_invalid_rows(auth_client, app, category):
    csv_text = (
        "Ngày,Loại,Danh mục,Số tiền,Ghi chú,Phương thức\n"
        '21/11/2026,chi,an uong,"50.000",Ăn trưa,cash\n'
        '2026-11-20,expense,Ăn uống,"1.250.000",Đi siêu thị,bank\n'
        "2026-11-19,expense,Không tồn tại,10000,sai danh muc,cash\n"
        "2026-11-18,income,Ăn uống,10000,sai loai,cash\n"
        "khong-phai-ngay,expense,Ăn uống,10000,sai ngay,cash\n"
        "2026-11-17,expense,Ăn uống,abc,sai tien,cash\n"
    )

    response = upload_csv(auth_client, csv_text)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Đã nhập 2 giao dịch" in html
    assert "Lỗi: 4" in html
    assert "Không tìm thấy danh mục" in html
    assert "Sai loại" not in html  # message thực tế là "Không tìm thấy danh mục chi"

    rows = transactions(app)
    assert len(rows) == 2
    assert rows[0].amount == Decimal("1250000.00")
    assert rows[0].occurred_at == date(2026, 11, 20)
    assert rows[0].payment_method == "bank"
    assert rows[1].amount == Decimal("50000.00")
    assert rows[1].occurred_at == date(2026, 11, 21)
    assert rows[1].note == "Ăn trưa"


def test_import_skips_blank_rows_and_matches_without_accents(
    auth_client, app, category
):
    csv_text = (
        "date,type,category,amount,note\n"
        ",,,\n"
        "2026-11-10,expense,AN UONG,20000,khong dau\n"
        ",,,,\n"
    )
    response = upload_csv(auth_client, csv_text)
    assert response.status_code == 200
    assert "Đã nhập 1 giao dịch" in response.get_data(as_text=True)

    rows = transactions(app)
    assert len(rows) == 1
    assert rows[0].note == "khong dau"


def test_import_does_not_accept_other_users_category(
    auth_client, app, other_category
):
    csv_text = (
        "Ngày,Loại,Danh mục,Số tiền\n"
        "2026-11-10,expense,Đi chợ,20000\n"
    )
    response = upload_csv(auth_client, csv_text)
    assert response.status_code == 200
    assert "Không tìm thấy danh mục" in response.get_data(as_text=True)

    with app.app_context():
        count = db.session.scalar(select(func.count()).select_from(Transaction))
    assert count == 0


def test_import_rejects_missing_required_headers(auth_client, app):
    response = upload_csv(
        auth_client,
        "Ngày,Loại\n2026-11-10,expense\n",
    )
    assert response.status_code == 200
    assert "Thiếu cột bắt buộc" in response.get_data(as_text=True)

    with app.app_context():
        count = db.session.scalar(select(func.count()).select_from(Transaction))
    assert count == 0
