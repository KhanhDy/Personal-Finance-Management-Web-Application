from datetime import date
from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook

from app.extensions import db
from app.models import Transaction


def add_tx(app, user_id, category_id, amount, type_="expense", occurred_at=date(2026, 11, 15), note="test"):
    with app.app_context():
        db.session.add(
            Transaction(
                user_id=user_id,
                category_id=category_id,
                type=type_,
                amount=Decimal(str(amount)),
                occurred_at=occurred_at,
                note=note,
            )
        )
        db.session.commit()


def test_reports_require_login(client):
    assert client.get("/reports").status_code == 302
    assert client.get("/reports/export.xlsx").status_code == 302
    assert client.get("/api/stats/by-category").status_code == 302
    assert client.get("/api/stats/monthly").status_code == 302
    assert client.get("/api/stats/daily").status_code == 302


def test_reports_totals_and_table(auth_client, app, user, category, income_category):
    add_tx(app, user, income_category, 1000000, type_="income")
    add_tx(app, user, category, 200000)

    response = auth_client.get("/reports?from=2026-11-01&to=2026-11-30")
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "1.000.000 ₫" in html
    assert "200.000 ₫" in html
    assert "800.000 ₫" in html
    assert "80.0%" in html
    assert "Tổng hợp theo danh mục chi tiêu" in html
    assert "100.0%" in html


def test_reports_swaps_invalid_range(auth_client, app, user, category):
    add_tx(app, user, category, 100000)
    response = auth_client.get("/reports?from=2026-11-30&to=2026-11-01")
    assert response.status_code == 200
    assert "100.000 ₫" in response.get_data(as_text=True)


def test_api_by_category_shape_and_isolation(
    auth_client, app, user, second_user, category, other_category
):
    add_tx(app, user, category, 300000)
    add_tx(app, user, category, 200000)
    add_tx(app, second_user, other_category, 9990000)

    response = auth_client.get(
        "/api/stats/by-category?from=2026-11-01&to=2026-11-30"
    )
    assert response.status_code == 200
    data = response.get_json()

    assert data["labels"] == ["Ăn uống"]
    assert data["values"] == [500000.0]
    assert isinstance(data["colors"], list) and len(data["colors"]) == 1


def test_api_by_category_empty(auth_client):
    response = auth_client.get("/api/stats/by-category?from=2020-01-01&to=2020-01-31")
    assert response.status_code == 200
    assert response.get_json() == {"labels": [], "values": [], "colors": []}


def test_api_monthly_returns_12_months(auth_client, app, user, category, income_category):
    add_tx(app, user, category, 250000, occurred_at=date(2026, 11, 10))
    add_tx(app, user, income_category, 2000000, type_="income", occurred_at=date(2026, 11, 5))

    response = auth_client.get("/api/stats/monthly?year=2026")
    assert response.status_code == 200
    data = response.get_json()

    assert len(data["labels"]) == 12
    assert data["labels"][0] == "2026-01"
    assert data["labels"][-1] == "2026-12"
    assert data["expense"][10] == 250000.0
    assert data["income"][10] == 2000000.0
    assert data["expense"][0] == 0.0


def test_api_monthly_default_uses_12_months_ending_today(auth_client, app, user, category):
    add_tx(app, user, category, 100000, occurred_at=date.today())
    data = auth_client.get("/api/stats/monthly").get_json()
    assert len(data["labels"]) == 12
    assert data["labels"][-1] == date.today().strftime("%Y-%m")


def test_api_daily_series(auth_client, app, user, category):
    add_tx(app, user, category, 100000, occurred_at=date(2026, 11, 1))
    add_tx(app, user, category, 50000, occurred_at=date(2026, 11, 3))

    data = auth_client.get(
        "/api/stats/daily?from=2026-11-01&to=2026-11-03"
    ).get_json()

    assert data["labels"] == ["01/11", "02/11", "03/11"]
    assert data["expense"] == [100000.0, 0.0, 50000.0]


def test_export_xlsx(auth_client, app, user, category):
    add_tx(app, user, category, 123000)

    response = auth_client.get("/reports/export.xlsx?from=2026-11-01&to=2026-11-30")
    assert response.status_code == 200
    assert response.mimetype == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.data[:2] == b"PK"
    assert len(response.data) > 3000

    sheet = load_workbook(BytesIO(response.data)).active
    assert sheet["B5"].value == "0 ₫"
    assert sheet["B6"].value == "123.000 ₫"
    assert sheet["B7"].value == "-123.000 ₫"
