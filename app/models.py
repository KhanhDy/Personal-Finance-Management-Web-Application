"""Mô hình dữ liệu theo ERD đã chốt (xem ROADMAP.md mục 3).

Quy ước:
- Tiền dùng Numeric(14, 2) + Decimal ở tầng Python, không dùng float.
- Category.user_id = NULL nghĩa là danh mục mặc định dùng chung.
- Mọi bảng nghiệp vụ đều có user_id để lọc dữ liệu theo chủ sở hữu.
"""

from datetime import datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db

TRANSACTION_TYPES = ("income", "expense")
PAYMENT_METHODS = ("cash", "bank", "card", "ewallet")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True, index=True)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="VND")
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    categories = db.relationship(
        "Category", back_populates="user", cascade="all, delete-orphan"
    )
    transactions = db.relationship(
        "Transaction", back_populates="user", cascade="all, delete-orphan"
    )
    budgets = db.relationship(
        "Budget", back_populates="user", cascade="all, delete-orphan"
    )
    recurring_rules = db.relationship(
        "RecurringTransaction", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class Category(TimestampMixin, db.Model):
    __tablename__ = "categories"
    __table_args__ = (
        db.UniqueConstraint("user_id", "name", "type", name="uq_category_user_name_type"),
        db.CheckConstraint(
            "type IN ('income', 'expense')", name="ck_category_type"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    # NULL = danh mục mặc định dùng chung cho mọi người dùng
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name = db.Column(db.String(50), nullable=False)
    type = db.Column(db.String(7), nullable=False)
    icon = db.Column(db.String(30), nullable=False, default="bi-tag")
    color = db.Column(db.String(7), nullable=False, default="#6c757d")

    user = db.relationship("User", back_populates="categories")
    transactions = db.relationship("Transaction", back_populates="category")
    budgets = db.relationship("Budget", back_populates="category")
    recurring_rules = db.relationship("RecurringTransaction", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.name} ({self.type})>"


class Transaction(TimestampMixin, db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        db.CheckConstraint(
            "type IN ('income', 'expense')", name="ck_transaction_type"
        ),
        db.CheckConstraint("amount > 0", name="ck_transaction_amount_positive"),
        db.CheckConstraint(
            "payment_method IN ('cash', 'bank', 'card', 'ewallet')",
            name="ck_transaction_payment_method",
        ),
        db.Index("ix_transaction_user_occurred", "user_id", "occurred_at"),
        db.Index("ix_transaction_user_category", "user_id", "category_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    type = db.Column(db.String(7), nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    note = db.Column(db.String(255))
    occurred_at = db.Column(db.Date, nullable=False, index=True)
    payment_method = db.Column(db.String(20), nullable=False, default="cash")

    user = db.relationship("User", back_populates="transactions")
    category = db.relationship("Category", back_populates="transactions")

    @property
    def signed_amount(self) -> Decimal:
        """Số tiền có dấu để cộng số dư: thu dương, chi âm."""
        return self.amount if self.type == "income" else -self.amount

    def __repr__(self) -> str:
        return f"<Transaction {self.type} {self.amount} {self.occurred_at}>"


class Budget(TimestampMixin, db.Model):
    __tablename__ = "budgets"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id", "category_id", "period", name="uq_budget_user_category_period"
        ),
        db.CheckConstraint("amount_limit > 0", name="ck_budget_amount_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    # NULL = ngân sách tổng cho cả tháng
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), nullable=True
    )
    period = db.Column(db.String(7), nullable=False)  # 'YYYY-MM'
    amount_limit = db.Column(db.Numeric(14, 2), nullable=False)

    user = db.relationship("User", back_populates="budgets")
    category = db.relationship("Category", back_populates="budgets")

    def __repr__(self) -> str:
        return f"<Budget {self.period} limit={self.amount_limit}>"


class RecurringTransaction(TimestampMixin, db.Model):
    """Mẫu giao dịch định kỳ (tiền nhà, subscription...).

    Mỗi kỳ sẽ sinh một Transaction vào ngày ``day_of_month`` (1–28 để tháng 2
    không bị tràn). ``last_run`` là ngày đã sinh gần nhất, dùng để chống trùng.
    """

    __tablename__ = "recurring_transactions"
    __table_args__ = (
        db.CheckConstraint(
            "type IN ('income', 'expense')", name="ck_recurring_type"
        ),
        db.CheckConstraint("amount > 0", name="ck_recurring_amount_positive"),
        db.CheckConstraint(
            "payment_method IN ('cash', 'bank', 'card', 'ewallet')",
            name="ck_recurring_payment_method",
        ),
        db.CheckConstraint(
            "day_of_month BETWEEN 1 AND 28", name="ck_recurring_day_of_month"
        ),
        db.Index("ix_recurring_user_active", "user_id", "is_active"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    type = db.Column(db.String(7), nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    note = db.Column(db.String(255))
    payment_method = db.Column(db.String(20), nullable=False, default="cash")
    day_of_month = db.Column(db.Integer, nullable=False, default=1)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    last_run = db.Column(db.Date)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    user = db.relationship("User", back_populates="recurring_rules")
    category = db.relationship("Category", back_populates="recurring_rules")

    def __repr__(self) -> str:
        return f"<RecurringTransaction {self.type} {self.amount} day={self.day_of_month}>"
