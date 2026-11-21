from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.extensions import db
from app.models import Transaction
from app.utils import vnd


def add_transaction(app, user_id, category_id, amount, type_="expense", occurred_at=None, note="ghi chu"):
    with app.app_context():
        transaction = Transaction(
            user_id=user_id,
            category_id=category_id,
            type=type_,
            amount=Decimal(str(amount)),
            occurred_at=occurred_at or date(2026, 11, 21),
            note=note,
        )
        db.session.add(transaction)
        db.session.commit()
        return transaction.id


def get_transaction(app, transaction_id):
    with app.app_context():
        return db.session.get(Transaction, transaction_id)


def form_payload(category_id, **overrides):
    data = {
        "type": "expense",
        "amount": "250000",
        "category_id": str(category_id),
        "occurred_at": "2026-11-21",
        "payment_method": "cash",
        "note": "An trua",
    }
    data.update(overrides)
    return data


def test_vnd_filter():
    assert vnd(1250000) == "1.250.000 ₫"
    assert vnd(Decimal("250000.00")) == "250.000 ₫"
    assert vnd(-45000) == "-45.000 ₫"
    assert vnd(None) == "0 ₫"


# ---------------------------------------------------------------- access control


def test_list_requires_login(client):
    assert client.get("/transactions").status_code == 302


def test_new_requires_login(client):
    assert client.get("/transactions/new").status_code == 302


# ---------------------------------------------------------------- create


def test_create_transaction(auth_client, app, category):
    response = auth_client.post("/transactions/new", data=form_payload(category))
    assert response.status_code == 302
    assert response.headers["Location"] == "/transactions"

    with app.app_context():
        transaction = db.session.scalar(select(Transaction))
        assert transaction is not None
        assert transaction.amount == Decimal("250000.00")
        assert transaction.category_id == category
        assert transaction.note == "An trua"

    page = auth_client.get("/transactions").get_data(as_text=True)
    assert "Đã thêm giao dịch" in page
    assert "An trua" in page


def test_create_rejects_zero_and_negative_amount(auth_client, category):
    for amount in ("0", "-1000"):
        response = auth_client.post(
            "/transactions/new", data=form_payload(category, amount=amount)
        )
        assert response.status_code == 200
        assert "Số tiền phải lớn hơn 0" in response.get_data(as_text=True)


def test_create_rejects_non_numeric_amount(auth_client, category):
    response = auth_client.post(
        "/transactions/new", data=form_payload(category, amount="abc")
    )
    assert "số hợp lệ" in response.get_data(as_text=True)


def test_create_rejects_other_users_category(auth_client, other_category):
    response = auth_client.post(
        "/transactions/new", data=form_payload(other_category)
    )
    assert "Danh mục không hợp lệ" in response.get_data(as_text=True)


def test_create_rejects_category_type_mismatch(auth_client, category):
    response = auth_client.post(
        "/transactions/new",
        data=form_payload(category, type="income"),
    )
    assert "Danh mục không hợp lệ" in response.get_data(as_text=True)


def test_create_rejects_missing_category(auth_client, category):
    response = auth_client.post(
        "/transactions/new", data=form_payload(0)
    )
    assert "Vui lòng chọn danh mục" in response.get_data(as_text=True)


# ---------------------------------------------------------------- edit / delete


def test_edit_own_transaction(auth_client, app, user, category, income_category):
    transaction_id = add_transaction(app, user, category, 100000)
    response = auth_client.post(
        f"/transactions/{transaction_id}/edit",
        data=form_payload(income_category, type="income", amount="500000", note="Luong thang"),
    )
    assert response.status_code == 302

    updated = get_transaction(app, transaction_id)
    assert updated.type == "income"
    assert updated.amount == Decimal("500000.00")
    assert updated.category_id == income_category
    assert updated.note == "Luong thang"


def test_edit_other_users_transaction_returns_404(auth_client, app, second_user, category):
    transaction_id = add_transaction(app, second_user, category, 100000)
    assert auth_client.get(f"/transactions/{transaction_id}/edit").status_code == 404
    assert (
        auth_client.post(
            f"/transactions/{transaction_id}/edit", data=form_payload(category)
        ).status_code
        == 404
    )


def test_delete_own_transaction(auth_client, app, user, category):
    transaction_id = add_transaction(app, user, category, 100000)
    response = auth_client.post(f"/transactions/{transaction_id}/delete")
    assert response.status_code == 302
    assert get_transaction(app, transaction_id) is None


def test_delete_other_users_transaction_returns_404(auth_client, app, second_user, category):
    transaction_id = add_transaction(app, second_user, category, 100000)
    assert auth_client.post(f"/transactions/{transaction_id}/delete").status_code == 404


def test_delete_requires_post(auth_client, app, user, category):
    transaction_id = add_transaction(app, user, category, 100000)
    assert auth_client.get(f"/transactions/{transaction_id}/delete").status_code == 405


# ---------------------------------------------------------------- filters


def test_list_filters(auth_client, app, user, category, income_category):
    add_transaction(app, user, category, 100000, note="cafe", occurred_at=date(2026, 11, 21))
    add_transaction(app, user, income_category, 1000000, type_="income", note="luong", occurred_at=date(2026, 11, 20))
    add_transaction(app, user, category, 200000, note="xe buyt", occurred_at=date(2026, 10, 15))

    def page(query):
        return auth_client.get(f"/transactions?{query}").get_data(as_text=True)

    html = page("from=2026-11-01&to=2026-11-30")
    assert "cafe" in html and "luong" in html and "xe buyt" not in html

    html = page("type=income")
    assert "luong" in html and "cafe" not in html

    html = page("q=cafe")
    assert "cafe" in html and "luong" not in html

    html = page(f"category={category}")
    assert "cafe" in html and "luong" not in html

    html = page("from=2026-11-21&to=2026-11-21")
    assert "cafe" in html and "luong" not in html


def test_list_pagination(auth_client, app, user, category):
    for index in range(25):
        add_transaction(app, user, category, 10000 + index, note=f"dòng {index}")

    first = auth_client.get("/transactions").get_data(as_text=True)
    second = auth_client.get("/transactions?page=2").get_data(as_text=True)

    assert first.count(">Xoá</button>") == 20
    assert second.count(">Xoá</button>") == 5
    assert "page-item active" in second


# ---------------------------------------------------------------- dashboard


def test_dashboard_shows_current_month_totals(auth_client, app, user, category, income_category):
    today = date.today()
    add_transaction(app, user, income_category, 1000000, type_="income", occurred_at=today, note="thu thang nay")
    add_transaction(app, user, category, 200000, occurred_at=today, note="chi thang nay")

    # tạo giao dịch tháng trước bằng cách lùi 1 ngày từ đầu tháng hiện tại
    from datetime import timedelta

    last_month_day = today.replace(day=1) - timedelta(days=1)
    add_transaction(app, user, category, 1234567, occurred_at=last_month_day, note="chi thang truoc")

    html = auth_client.get("/").get_data(as_text=True)
    assert "thu thang nay" in html
    assert "chi thang nay" in html
    assert "1.000.000 ₫" in html
    assert "200.000 ₫" in html
    assert "800.000 ₫" in html


def test_dashboard_recent_transactions_limited_to_five(auth_client, app, user, category):
    for day in range(1, 8):
        add_transaction(
            app,
            user,
            category,
            10000 + day,
            occurred_at=date(2026, 11, day),
            note=f"mark-{day}",
        )

    html = auth_client.get("/").get_data(as_text=True)
    assert html.count("mark-") == 5
