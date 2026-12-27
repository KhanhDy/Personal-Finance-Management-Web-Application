"""Route xác thực: đăng ký, đăng nhập, đăng xuất, đổi mật khẩu."""

from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..defaults import seed_default_categories
from ..extensions import db
from ..models import User
from . import bp
from .forms import ChangePasswordForm, LoginForm, RegistrationForm


def is_safe_next_url(target: str | None) -> bool:
    """Chỉ chấp nhận đường dẫn nội bộ, chặn open redirect."""
    if not target:
        return False
    parts = urlsplit(target)
    return (
        parts.scheme == ""
        and parts.netloc == ""
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
    )


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # cần id để gắn danh mục mặc định
        seed_default_categories(user.id)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Tên đăng nhập hoặc email đã được sử dụng.", "danger")
            return render_template("auth/register.html", form=form)

        flash("Đăng ký thành công. Hãy đăng nhập để tiếp tục.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data.strip().lower()
        user = db.session.scalar(
            select(User).where(func.lower(User.username) == username)
        )
        if user is None or not user.check_password(form.password.data):
            # Thông báo chung, không tiết lộ tài khoản có tồn tại hay không
            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "danger")
            return render_template("auth/login.html", form=form)

        if not user.is_active:
            flash("Tài khoản đã bị vô hiệu hoá.", "warning")
            return render_template("auth/login.html", form=form)

        login_user(user, remember=form.remember.data)
        flash(f"Đăng nhập thành công. Xin chào, {user.username}!", "success")

        next_page = request.args.get("next")
        if is_safe_next_url(next_page):
            return redirect(next_page)
        return redirect(url_for("main.index"))

    return render_template("auth/login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("Bạn đã đăng xuất khỏi hệ thống thành công.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            flash("Mật khẩu hiện tại không đúng.", "danger")
        elif form.old_password.data == form.new_password.data:
            flash("Mật khẩu mới phải khác mật khẩu hiện tại.", "warning")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Đã đổi mật khẩu thành công.", "success")
            return redirect(url_for("main.index"))

    return render_template("auth/password.html", form=form)
