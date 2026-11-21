"""Form tạo/sửa mẫu giao dịch định kỳ."""

from datetime import date
from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DateField,
    IntegerField,
    SelectField,
    StringField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    InputRequired,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)

from ..transactions.forms import AmountField, CategorySelectField, PAYMENT_METHODS


class RecurringForm(FlaskForm):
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
    day_of_month = IntegerField(
        "Ngày sinh trong tháng",
        default=1,
        validators=[
            InputRequired("Vui lòng nhập ngày sinh."),
            NumberRange(1, 28, message="Ngày sinh phải từ 1 đến 28."),
        ],
    )
    start_date = DateField(
        "Bắt đầu từ",
        default=date.today,
        validators=[DataRequired("Vui lòng chọn ngày bắt đầu.")],
    )
    end_date = DateField(
        "Kết thúc (không bắt buộc)",
        validators=[Optional()],
    )
    payment_method = SelectField(
        "Phương thức thanh toán", choices=PAYMENT_METHODS, default="cash"
    )
    note = StringField(
        "Ghi chú",
        validators=[Optional(), Length(max=255, message="Ghi chú tối đa 255 ký tự.")],
    )
    is_active = BooleanField("Đang bật", default=True)
    submit = SubmitField("Lưu mẫu định kỳ")

    def validate_amount(self, field) -> None:
        if field.data is None:
            raise ValidationError("Số tiền phải là một số hợp lệ.")
        if field.data <= Decimal("0"):
            raise ValidationError("Số tiền phải lớn hơn 0.")

    def validate_end_date(self, field) -> None:
        if field.data and self.start_date.data and field.data < self.start_date.data:
            raise ValidationError("Ngày kết thúc phải sau ngày bắt đầu.")
