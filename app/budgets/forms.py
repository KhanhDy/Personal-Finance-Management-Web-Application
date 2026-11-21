"""Form đặt/sửa ngân sách tháng."""

from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import InputRequired, Regexp, ValidationError

PERIOD_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


class BudgetAmountField(DecimalField):
    def process_formdata(self, valuelist):
        try:
            super().process_formdata(valuelist)
        except (ValueError, TypeError) as exc:
            self.data = None
            raise ValueError("Hạn mức phải là một số hợp lệ.") from exc


class BudgetForm(FlaskForm):
    category_id = SelectField(
        "Danh mục",
        coerce=int,
        choices=[(0, "Ngân sách tổng (tất cả chi tiêu)")],
        validators=[InputRequired("Vui lòng chọn danh mục.")],
    )
    period = StringField(
        "Tháng",
        validators=[
            InputRequired("Vui lòng chọn tháng."),
            Regexp(
                PERIOD_PATTERN,
                message="Tháng phải có dạng YYYY-MM, ví dụ 2026-11.",
            ),
        ],
    )
    amount_limit = BudgetAmountField("Hạn mức chi")
    submit = SubmitField("Lưu ngân sách")

    def validate_amount_limit(self, field) -> None:
        if field.data is None:
            raise ValidationError("Hạn mức phải là một số hợp lệ.")
        if field.data <= Decimal("0"):
            raise ValidationError("Hạn mức phải lớn hơn 0.")
