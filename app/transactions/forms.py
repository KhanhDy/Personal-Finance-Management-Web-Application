"""Form thêm/sửa giao dịch."""

from datetime import date
from decimal import Decimal

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import DateField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    StopValidation,
    ValidationError,
)

PAYMENT_METHODS = [
    ("cash", "Tiền mặt"),
    ("bank", "Chuyển khoản"),
    ("card", "Thẻ"),
    ("ewallet", "Ví điện tử"),
]


class AmountField(DecimalField):
    """DecimalField có thông báo lỗi tiếng Việt."""

    def process_formdata(self, valuelist):
        try:
            super().process_formdata(valuelist)
        except (ValueError, TypeError) as exc:
            self.data = None
            raise ValueError("Số tiền phải là một số hợp lệ.") from exc


class CategorySelectField(SelectField):
    """SelectField chỉ chấp nhận danh mục có trong choices."""

    def pre_validate(self, form):
        if self.data and not any(value == self.data for value, _ in self.choices):
            raise StopValidation("Danh mục không hợp lệ cho loại giao dịch.")


class TransactionForm(FlaskForm):
    type = SelectField(
        "Loại giao dịch",
        choices=[("expense", "Chi tiêu"), ("income", "Thu nhập")],
        validators=[DataRequired()],
        default="expense",
    )
    amount = AmountField("Số tiền", places=2)
    category_id = CategorySelectField(
        "Danh mục",
        coerce=int,
        choices=[(0, "— Chọn danh mục —")],
        validators=[DataRequired("Vui lòng chọn danh mục.")],
    )
    occurred_at = DateField(
        "Ngày giao dịch",
        default=date.today,
        validators=[DataRequired("Vui lòng chọn ngày.")],
    )
    payment_method = SelectField(
        "Phương thức thanh toán", choices=PAYMENT_METHODS, default="cash"
    )
    note = StringField(
        "Ghi chú",
        validators=[Optional(), Length(max=255, message="Ghi chú tối đa 255 ký tự.")],
    )
    submit = SubmitField("Lưu giao dịch")

    def validate_amount(self, field) -> None:
        if field.data is None:
            raise ValidationError("Số tiền phải là một số hợp lệ.")
        if field.data <= Decimal("0"):
            raise ValidationError("Số tiền phải lớn hơn 0.")


class CSVImportForm(FlaskForm):
    file = FileField(
        "Tệp CSV",
        validators=[
            FileRequired("Vui lòng chọn tệp CSV."),
            FileAllowed(["csv", "txt"], "Chỉ chấp nhận tệp .csv hoặc .txt."),
        ],
    )
    submit = SubmitField("Nhập dữ liệu")
