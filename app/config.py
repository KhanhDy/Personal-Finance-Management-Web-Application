"""Cấu hình ứng dụng theo môi trường.

Mặc định kết nối MySQL (PyMySQL). Có thể ghi đè toàn bộ bằng DATABASE_URL.
"""

import os
import secrets
from urllib.parse import quote_plus


def build_mysql_uri() -> str:
    """Ghép URI MySQL từ các biến MYSQL_* trong .env."""
    user = os.environ.get("MYSQL_USER", "root")
    password = quote_plus(os.environ.get("MYSQL_PASSWORD", ""))
    host = os.environ.get("MYSQL_HOST", "127.0.0.1")
    port = os.environ.get("MYSQL_PORT", "3306")
    database = os.environ.get("MYSQL_DB", "personal_finance")
    return (
        f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        "?charset=utf8mb4"
    )


def database_uri() -> str:
    """Chọn URI CSDL, thêm driver PyMySQL cho URI MySQL từ Render/Railway."""
    uri = os.environ.get("DATABASE_URL")
    if not uri:
        return build_mysql_uri()
    if uri.startswith("mysql://"):
        return "mysql+pymysql://" + uri[len("mysql://") :]
    return uri


def secret_key() -> str:
    """Lấy SECRET_KEY từ môi trường; khi dev sinh key ngẫu nhiên, production bắt buộc có."""
    value = os.environ.get("SECRET_KEY")
    if value:
        return value
    debug = os.environ.get("FLASK_DEBUG", "1").strip().lower()
    if debug in {"1", "true", "yes"}:
        return secrets.token_hex(32)
    raise RuntimeError(
        "Thiếu SECRET_KEY. Hãy đặt biến môi trường SECRET_KEY trước khi chạy production."
    )


class Config:
    SECRET_KEY = secret_key()

    # Ưu tiên DATABASE_URL nếu có, ngược lại ghép từ MYSQL_*
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,   # tự kiểm tra kết nối trước khi dùng
        "pool_recycle": 280,     # tránh MySQL đóng connection idle (wait_timeout)
    }

    # Phân trang
    TRANSACTIONS_PER_PAGE = 20

    # Cookie bảo mật
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
