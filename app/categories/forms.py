"""Form thêm/sửa danh mục."""

from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp

ICON_CHOICES = [
    ("bi-tag", "Thẻ"),
    ("bi-cart", "Giỏ hàng"),
    ("bi-egg-fried", "Ăn uống"),
    ("bi-cup-hot", "Cà phê"),
    ("bi-bus-front", "Xe buýt"),
    ("bi-fuel-pump", "Xăng xe"),
    ("bi-receipt", "Hoá đơn"),
    ("bi-house", "Nhà cửa"),
    ("bi-heart-pulse", "Sức khoẻ"),
    ("bi-book", "Giáo dục"),
    ("bi-controller", "Giải trí"),
    ("bi-cash-stack", "Tiền mặt"),
    ("bi-gift", "Quà tặng"),
    ("bi-phone", "Điện thoại"),
    ("bi-wallet2", "Ví"),
]


class CategoryForm(FlaskForm):
    name = StringField(
        "Tên danh mục",
        validators=[
            DataRequired("Vui lòng nhập tên danh mục."),
            Length(min=2, max=50, message="Tên danh mục từ 2 đến 50 ký tự."),
        ],
    )
    type = SelectField(
        "Loại",
        choices=[("expense", "Chi tiêu"), ("income", "Thu nhập")],
        validators=[DataRequired()],
    )
    icon = SelectField("Biểu tượng", choices=ICON_CHOICES, default="bi-tag")
    color = StringField(
        "Màu hiển thị",
        default="#2f6fed",
        validators=[
            DataRequired("Vui lòng chọn màu."),
            Regexp(r"^#[0-9A-Fa-f]{6}$", message="Màu phải có dạng #RRGGBB."),
        ],
    )
    submit = SubmitField("Lưu danh mục")
