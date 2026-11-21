"""Kiểm thử cách tạo URI kết nối CSDL cho các môi trường."""

import pytest

from app.config import build_mysql_uri, database_uri, secret_key


def test_build_mysql_uri(monkeypatch):
    monkeypatch.setenv("MYSQL_USER", "demo_user")
    monkeypatch.setenv("MYSQL_PASSWORD", "p@ss word")
    monkeypatch.setenv("MYSQL_HOST", "db.local")
    monkeypatch.setenv("MYSQL_PORT", "3307")
    monkeypatch.setenv("MYSQL_DB", "finance")

    uri = build_mysql_uri()

    assert uri == (
        "mysql+pymysql://demo_user:p%40ss+word@db.local:3307/finance?charset=utf8mb4"
    )


def test_database_uri_falls_back_to_mysql_env(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert database_uri() == build_mysql_uri()


def test_database_uri_adds_pymysql_driver(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", "mysql://user:pass@host:3306/personal_finance"
    )

    assert database_uri() == "mysql+pymysql://user:pass@host:3306/personal_finance"


def test_database_uri_keeps_explicit_driver(monkeypatch):
    uri = "mysql+pymysql://user:pass@host:3306/personal_finance"
    monkeypatch.setenv("DATABASE_URL", uri)

    assert database_uri() == uri


def test_database_uri_allows_other_dialects(monkeypatch):
    uri = "postgresql://user:pass@host:5432/finance"
    monkeypatch.setenv("DATABASE_URL", uri)

    assert database_uri() == uri


def test_secret_key_comes_from_environment(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "khoa-bi-mat")

    assert secret_key() == "khoa-bi-mat"


def test_secret_key_is_random_for_development(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("FLASK_DEBUG", "1")

    first, second = secret_key(), secret_key()

    assert first != second
    assert len(first) == 64


def test_secret_key_is_required_in_production(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("FLASK_DEBUG", "0")

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        secret_key()
