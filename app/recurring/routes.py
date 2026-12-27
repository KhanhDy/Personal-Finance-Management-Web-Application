"""Route quản lý giao dịch định kỳ + sinh giao dịch đến hạn."""

from datetime import date

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_, select

from ..extensions import db
from ..models import Category, RecurringTransaction
from ..recurring_core import generate_due_transactions, next_due_date
from . import bp
from .forms import RecurringForm


def visible_categories():
    return list(
        db.session.scalars(
            select(Category)
            .where(
                or_(Category.user_id == current_user.id, Category.user_id.is_(None))
            )
            .order_by(Category.type, Category.name)
        )
    )


def prepare_choices(form: RecurringForm, categories) -> None:
    form.category_id.choices = [(0, "— Chọn danh mục —")] + [
        (
            category.id,
            f"{'Thu' if category.type == 'income' else 'Chi'} · {category.name}",
        )
        for category in categories
    ]


def own_rule_or_404(rule_id: int) -> RecurringTransaction:
    rule = db.session.get(RecurringTransaction, rule_id)
    if rule is None or rule.user_id != current_user.id:
        abort(404)
    return rule


def validate_category(form: RecurringForm) -> bool:
    category = db.session.get(Category, form.category_id.data or 0)
    if (
        category is None
        or category.user_id not in (None, current_user.id)
        or category.type != form.type.data
    ):
        form.category_id.errors.append("Danh mục không hợp lệ cho loại giao dịch.")
        return False
    return True


def apply_form(rule: RecurringTransaction, form: RecurringForm) -> None:
    rule.category_id = form.category_id.data
    rule.type = form.type.data
    rule.amount = form.amount.data
    rule.payment_method = form.payment_method.data
    rule.day_of_month = form.day_of_month.data
    rule.start_date = form.start_date.data
    rule.end_date = form.end_date.data
    rule.note = (form.note.data or "").strip() or None
    rule.is_active = form.is_active.data


@bp.get("")
@login_required
def index():
    generated = generate_due_transactions(current_user.id)
    if generated:
        flash(f"Đã tự động sinh {generated} giao dịch định kỳ đến hạn.", "info")

    rules = list(
        db.session.scalars(
            select(RecurringTransaction)
            .where(RecurringTransaction.user_id == current_user.id)
            .order_by(RecurringTransaction.is_active.desc(), RecurringTransaction.id)
        )
    )
    today = date.today()
    rows = [
        {"rule": rule, "next_due": next_due_date(rule, today)} for rule in rules
    ]
    return render_template("recurring/index.html", rows=rows, today=today)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = RecurringForm()
    categories = visible_categories()
    prepare_choices(form, categories)

    if request.method == "GET":
        today = date.today()
        form.day_of_month.data = min(today.day, 28)
        form.start_date.data = today

    if form.validate_on_submit():
        if validate_category(form):
            rule = RecurringTransaction(user_id=current_user.id)
            apply_form(rule, form)
            db.session.add(rule)
            db.session.commit()
            generated = generate_due_transactions(current_user.id)
            flash(
                "Đã tạo mẫu giao dịch định kỳ thành công."
                + (f" Đã sinh {generated} giao dịch đến hạn." if generated else ""),
                "success",
            )
            return redirect(url_for("recurring.index"))

    return render_template(
        "recurring/form.html", form=form, categories=categories, rule=None
    )


@bp.route("/<int:rule_id>/edit", methods=["GET", "POST"])
@login_required
def edit(rule_id: int):
    rule = own_rule_or_404(rule_id)
    form = RecurringForm(obj=rule)
    categories = visible_categories()
    prepare_choices(form, categories)

    if form.validate_on_submit():
        if validate_category(form):
            apply_form(rule, form)
            db.session.commit()
            generated = generate_due_transactions(current_user.id)
            flash(
                "Đã cập nhật mẫu định kỳ thành công."
                + (f" Đã sinh {generated} giao dịch đến hạn." if generated else ""),
                "success",
            )
            return redirect(url_for("recurring.index"))

    return render_template(
        "recurring/form.html", form=form, categories=categories, rule=rule
    )


@bp.post("/run")
@login_required
def run():
    generated = generate_due_transactions(current_user.id)
    if generated:
        flash(f"Đã sinh {generated} giao dịch định kỳ thành công.", "success")
    else:
        flash("Không có kỳ nào đến hạn cần sinh thêm.", "info")
    return redirect(url_for("recurring.index"))


@bp.post("/<int:rule_id>/delete")
@login_required
def delete(rule_id: int):
    rule = own_rule_or_404(rule_id)
    db.session.delete(rule)
    db.session.commit()
    flash(
        "Đã xoá mẫu định kỳ thành công. Các giao dịch đã sinh vẫn được giữ lại.",
        "success",
    )
    return redirect(url_for("recurring.index"))
