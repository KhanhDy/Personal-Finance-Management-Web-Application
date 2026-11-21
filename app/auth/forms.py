"""Form đăng ký, đăng nhập, đổi mật khẩu."""

from flask_wtf import FlaskForm
from sqlalchemy import func, select
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Regexp,
    ValidationError,
)

from ..extensions import db
from ..models import User

USERNAME_PATTERN = r"^[A-Za-z0-9_.]+$"


class RegistrationForm(FlaskForm):
    username = StringField(
        "Tên đăng nhập",
        validators=[
            DataRequired("Vui lòng nhập tên đăng nhập."),
            Length(min=3, max=50, message="Tên đăng nhập từ 3 đến 50 ký tự."),
            Regexp(
                USERNAME_PATTERN,
                message="Chỉ dùng chữ không dấu, số, dấu chấm và gạch dưới.",
            ),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired("Vui lòng nhập email."),
            Length(max=120, message="Email tối đa 120 ký tự."),
            Email("Email không hợp lệ."),
        ],
    )
    password = PasswordField(
        "Mật khẩu",
        validators=[
            DataRequired("Vui lòng nhập mật khẩu."),
            Length(min=8, max=128, message="Mật khẩu phải có ít nhất 8 ký tự."),
        ],
    )
    confirm_password = PasswordField(
        "Nhập lại mật khẩu",
        validators=[
            DataRequired("Vui lòng nhập lại mật khẩu."),
            EqualTo("password", message="Mật khẩu nhập lại không khớp."),
        ],
    )
    submit = SubmitField("Tạo tài khoản")

    def validate_username(self, field: StringField) -> None:
        username = (field.data or "").strip()
        exists = db.session.scalar(
            select(User.id).where(func.lower(User.username) == username.lower())
        )
        if exists is not None:
            raise ValidationError("Tên đăng nhập đã được sử dụng.")

    def validate_email(self, field: StringField) -> None:
        email = (field.data or "").strip().lower()
        exists = db.session.scalar(
            select(User.id).where(func.lower(User.email) == email)
        )
        if exists is not None:
            raise ValidationError("Email đã được sử dụng.")


class LoginForm(FlaskForm):
    username = StringField(
        "Tên đăng nhập", validators=[DataRequired("Vui lòng nhập tên đăng nhập.")]
    )
    password = PasswordField(
        "Mật khẩu", validators=[DataRequired("Vui lòng nhập mật khẩu.")]
    )
    remember = BooleanField("Ghi nhớ đăng nhập")
    submit = SubmitField("Đăng nhập")


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField(
        "Mật khẩu hiện tại", validators=[DataRequired("Vui lòng nhập mật khẩu hiện tại.")]
    )
    new_password = PasswordField(
        "Mật khẩu mới",
        validators=[
            DataRequired("Vui lòng nhập mật khẩu mới."),
            Length(min=8, max=128, message="Mật khẩu phải có ít nhất 8 ký tự."),
        ],
    )
    confirm_password = PasswordField(
        "Nhập lại mật khẩu mới",
        validators=[
            DataRequired("Vui lòng nhập lại mật khẩu mới."),
            EqualTo("new_password", message="Mật khẩu nhập lại không khớp."),
        ],
    )
    submit = SubmitField("Đổi mật khẩu")
