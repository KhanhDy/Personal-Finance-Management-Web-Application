"""Danh mục mặc định được tạo cho mỗi tài khoản mới."""

from .extensions import db
from .models import Category

# (name, type, icon, color)
DEFAULT_CATEGORIES = [
    ("Lương", "income", "bi-cash-stack", "#1e7a45"),
    ("Thưởng", "income", "bi-gift", "#2f9e44"),
    ("Thu nhập khác", "income", "bi-plus-circle", "#37b24d"),
    ("Ăn uống", "expense", "bi-egg-fried", "#e8590c"),
    ("Di chuyển", "expense", "bi-bus-front", "#1c7ed6"),
    ("Hoá đơn", "expense", "bi-receipt", "#9c36b5"),
    ("Mua sắm", "expense", "bi-bag", "#d6336c"),
    ("Giải trí", "expense", "bi-controller", "#f08c00"),
    ("Sức khoẻ", "expense", "bi-heart-pulse", "#c92a2a"),
    ("Giáo dục", "expense", "bi-book", "#0b7285"),
    ("Khác", "expense", "bi-three-dots", "#6c757d"),
]


def seed_default_categories(user_id: int) -> None:
    """Thêm bộ danh mục mặc định cho user; gọi trong transaction hiện có."""
    for name, type_, icon, color in DEFAULT_CATEGORIES:
        db.session.add(
            Category(user_id=user_id, name=name, type=type_, icon=icon, color=color)
        )
