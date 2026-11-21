from sqlalchemy import func, select

from app.extensions import db
from app.models import User

VALID_REGISTRATION = {
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "matkhau123",
    "confirm_password": "matkhau123",
}


def user_count(app) -> int:
    with app.app_context():
        return db.session.scalar(select(func.count()).select_from(User))


def get_user(app, username: str) -> User:
    with app.app_context():
        return db.session.scalar(select(User).where(User.username == username))


# ---------------------------------------------------------------- access control


def test_dashboard_requires_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]
    assert "next=%2F" in response.headers["Location"]


def test_logout_requires_login(client):
    response = client.post("/auth/logout")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_authenticated_page_is_not_cached(auth_client):
    response = auth_client.get("/")
    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]


# ---------------------------------------------------------------- register


def test_register_success_creates_user_and_redirects_to_login(client, app):
    response = client.post("/auth/register", data=VALID_REGISTRATION, follow_redirects=True)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Đăng ký thành công" in html
    assert "Đăng nhập" in html

    created = get_user(app, "newuser")
    assert created is not None
    assert created.email == "newuser@example.com"
    # Mật khẩu phải được hash, không lưu plaintext
    assert created.password_hash != "matkhau123"
    assert created.check_password("matkhau123")


def test_register_duplicate_username_rejected(client, app, user):
    payload = {**VALID_REGISTRATION, "username": "anhpq"}
    response = client.post("/auth/register", data=payload)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Tên đăng nhập đã được sử dụng" in html
    assert user_count(app) == 1


def test_register_duplicate_email_rejected(client, app, user):
    payload = {**VALID_REGISTRATION, "email": "anhpq@example.com"}
    response = client.post("/auth/register", data=payload)
    html = response.get_data(as_text=True)
    assert "Email đã được sử dụng" in html
    assert user_count(app) == 1


def test_register_password_mismatch_rejected(client, app):
    payload = {**VALID_REGISTRATION, "confirm_password": "khac123456"}
    response = client.post("/auth/register", data=payload)
    html = response.get_data(as_text=True)
    assert "Không khớp" in html or "không khớp" in html
    assert user_count(app) == 0


def test_register_short_password_rejected(client, app):
    payload = {**VALID_REGISTRATION, "password": "123", "confirm_password": "123"}
    response = client.post("/auth/register", data=payload)
    assert "ít nhất 8 ký tự" in response.get_data(as_text=True)
    assert user_count(app) == 0


def test_duplicate_username_validation_is_case_insensitive(client, app, user):
    payload = {**VALID_REGISTRATION, "username": "AnhPQ"}
    response = client.post("/auth/register", data=payload)
    assert "đã được sử dụng" in response.get_data(as_text=True)
    assert user_count(app) == 1


# ---------------------------------------------------------------- login


def test_login_wrong_password_shows_generic_error(client, user):
    response = client.post(
        "/auth/login", data={"username": "anhpq", "password": "sai-mat-khau"}
    )
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "không đúng" in html
    assert "sai-mat-khau" not in html


def test_login_unknown_user_shows_same_error(client, user):
    response = client.post(
        "/auth/login", data={"username": "khongton", "password": "matkhau123"}
    )
    assert "không đúng" in response.get_data(as_text=True)


def test_login_success_redirects_to_dashboard(client, user):
    response = client.post(
        "/auth/login", data={"username": "anhpq", "password": "matkhau123"}
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    dashboard = client.get("/")
    html = dashboard.get_data(as_text=True)
    assert dashboard.status_code == 200
    assert "anhpq" in html


def test_login_is_case_insensitive_for_username(client, user):
    response = client.post(
        "/auth/login", data={"username": "AnhPQ", "password": "matkhau123"}
    )
    assert response.status_code == 302


def test_login_honours_safe_next(client, user):
    response = client.post(
        "/auth/login?next=/auth/password",
        data={"username": "anhpq", "password": "matkhau123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/password")


def test_login_blocks_external_next(client, user):
    response = client.post(
        "/auth/login?next=//evil.example.com/phish",
        data={"username": "anhpq", "password": "matkhau123"},
    )
    assert response.status_code == 302
    assert "evil.example.com" not in response.headers["Location"]
    assert response.headers["Location"] == "/"


# ---------------------------------------------------------------- sessions


def test_each_session_sees_own_account(app, client, user, second_user):
    client_a = app.test_client()
    client_b = app.test_client()

    assert client_a.post(
        "/auth/login", data={"username": "anhpq", "password": "matkhau123"}
    ).status_code == 302
    assert client_b.post(
        "/auth/login", data={"username": "thuha", "password": "matkhau456"}
    ).status_code == 302

    html_a = client_a.get("/").get_data(as_text=True)
    html_b = client_b.get("/").get_data(as_text=True)

    assert "anhpq" in html_a and "thuha@example.com" not in html_a
    assert "thuha" in html_b and "anhpq@example.com" not in html_b

    # Logout ở phiên A không ảnh hưởng phiên B
    client_a.post("/auth/logout")
    assert client_a.get("/").status_code == 302
    assert client_b.get("/").status_code == 200


# ---------------------------------------------------------------- logout


def test_logout_clears_session(auth_client):
    response = auth_client.post("/auth/logout", follow_redirects=True)
    assert response.status_code == 200
    assert "đã đăng xuất" in response.get_data(as_text=True)
    assert auth_client.get("/").status_code == 302


# ---------------------------------------------------------------- change password


def test_change_password_rejects_wrong_old_password(auth_client, app, user):
    response = auth_client.post(
        "/auth/password",
        data={
            "old_password": "sai-mat-khau",
            "new_password": "matkhaumoi123",
            "confirm_password": "matkhaumoi123",
        },
    )
    assert "Mật khẩu hiện tại không đúng" in response.get_data(as_text=True)
    assert get_user(app, "anhpq").check_password("matkhau123")


def test_change_password_updates_hash(auth_client, app, user):
    response = auth_client.post(
        "/auth/password",
        data={
            "old_password": "matkhau123",
            "new_password": "matkhaumoi123",
            "confirm_password": "matkhaumoi123",
        },
        follow_redirects=True,
    )
    html = response.get_data(as_text=True)
    assert "Đã đổi mật khẩu thành công" in html

    updated = get_user(app, "anhpq")
    assert updated.check_password("matkhaumoi123")
    assert not updated.check_password("matkhau123")


def test_change_password_rejects_same_password(auth_client, user):
    response = auth_client.post(
        "/auth/password",
        data={
            "old_password": "matkhau123",
            "new_password": "matkhau123",
            "confirm_password": "matkhau123",
        },
    )
    assert "phải khác mật khẩu hiện tại" in response.get_data(as_text=True)
