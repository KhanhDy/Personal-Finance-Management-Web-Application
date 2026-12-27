"""Route CRUD danh mục thu/chi."""

from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_, select

from ..extensions import db
from ..models import Category, RecurringTransaction, Transaction
from . import bp
from .forms import CategoryForm


def visible_categories():
    """Danh mục của user hiện tại + danh mục mặc định hệ thống."""
    return list(
        db.session.scalars(
            select(Category)
            .where(
                or_(Category.user_id == current_user.id, Category.user_id.is_(None))
            )
            .order_by(Category.type, Category.name)
        )
    )


def own_category_or_404(category_id: int) -> Category:
    category = db.session.get(Category, category_id)
    if category is None or category.user_id != current_user.id:
        abort(404)
    return category


def find_duplicate(name: str, type_: str, exclude_id: int | None = None):
    """So sánh bằng Python casefold để không phụ thuộc collation của CSDL."""
    categories = db.session.scalars(
        select(Category).where(
            Category.type == type_,
            or_(Category.user_id == current_user.id, Category.user_id.is_(None)),
        )
    ).all()
    target = name.strip().casefold()
    for category in categories:
        if category.id != exclude_id and category.name.strip().casefold() == target:
            return category.id
    return None


@bp.get("")
@login_required
def index():
    return render_template("categories/index.html", categories=visible_categories())


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        if find_duplicate(name, form.type.data) is not None:
            form.name.errors.append("Danh mục này đã tồn tại.")
        else:
            category = Category(
                user_id=current_user.id,
                name=name,
                type=form.type.data,
                icon=form.icon.data,
                color=form.color.data,
            )
            db.session.add(category)
            db.session.commit()
            flash(f"Đã thêm danh mục “{name}” thành công.", "success")
            return redirect(url_for("categories.index"))

    return render_template("categories/form.html", form=form, category=None)


@bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
def edit(category_id: int):
    category = own_category_or_404(category_id)
    form = CategoryForm(obj=category)
    if form.validate_on_submit():
        name = form.name.data.strip()
        if find_duplicate(name, form.type.data, exclude_id=category.id) is not None:
            form.name.errors.append("Danh mục này đã tồn tại.")
        else:
            category.name = name
            category.type = form.type.data
            category.icon = form.icon.data
            category.color = form.color.data
            db.session.commit()
            flash("Đã cập nhật danh mục thành công.", "success")
            return redirect(url_for("categories.index"))

    return render_template("categories/form.html", form=form, category=category)


@bp.post("/<int:category_id>/delete")
@login_required
def delete(category_id: int):
    category = own_category_or_404(category_id)
    transaction_count = db.session.scalar(
        select(func.count())
        .select_from(Transaction)
        .where(Transaction.category_id == category.id)
    )
    rule_count = db.session.scalar(
        select(func.count())
        .select_from(RecurringTransaction)
        .where(RecurringTransaction.category_id == category.id)
    )
    if transaction_count or rule_count:
        details = []
        if transaction_count:
            details.append(f"{transaction_count} giao dịch")
        if rule_count:
            details.append(f"{rule_count} mẫu định kỳ")
        flash(
            f"Không thể xoá “{category.name}”: danh mục đang có "
            + " và ".join(details)
            + ".",
            "danger",
        )
    else:
        db.session.delete(category)
        db.session.commit()
        flash(f"Đã xoá danh mục “{category.name}” thành công.", "success")

    return redirect(url_for("categories.index"))
