"""Route quản lý ngân sách theo tháng."""

from decimal import Decimal

from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Budget, Category
from ..stats import spending_by_category
from ..utils import current_period, parse_period
from . import bp
from .forms import BudgetForm


def expense_categories():
    return list(
        db.session.scalars(
            select(Category)
            .where(
                Category.type == "expense",
                or_(Category.user_id == current_user.id, Category.user_id.is_(None)),
            )
            .order_by(Category.name)
        )
    )


def prepare_choices(form: BudgetForm, categories) -> None:
    form.category_id.choices = [(0, "Ngân sách tổng (tất cả chi tiêu)")] + [
        (category.id, category.name) for category in categories
    ]


def own_budget_or_404(budget_id: int) -> Budget:
    budget = db.session.get(Budget, budget_id)
    if budget is None or budget.user_id != current_user.id:
        abort(404)
    return budget


def find_duplicate(category_id, period: str, exclude_id: int | None = None):
    stmt = select(Budget.id).where(
        Budget.user_id == current_user.id, Budget.period == period
    )
    if category_id is None:
        stmt = stmt.where(Budget.category_id.is_(None))
    else:
        stmt = stmt.where(Budget.category_id == category_id)
    if exclude_id is not None:
        stmt = stmt.where(Budget.id != exclude_id)
    return db.session.scalar(stmt)


def resolve_category(form: BudgetForm) -> bool:
    """category_id = 0 nghĩa là ngân sách tổng."""
    if form.category_id.data == 0:
        return True
    category = db.session.get(Category, form.category_id.data)
    if (
        category is None
        or category.type != "expense"
        or category.user_id not in (None, current_user.id)
    ):
        form.category_id.errors.append("Danh mục không hợp lệ cho ngân sách chi tiêu.")
        return False
    return True


@bp.get("")
@login_required
def index():
    period = request.args.get("period") or current_period()
    bounds = parse_period(period)
    if bounds is None:
        flash("Kỳ ngân sách không hợp lệ.", "warning")
        return redirect(url_for("budgets.index", period=current_period()))

    start, end = bounds
    budgets = list(
        db.session.scalars(
            select(Budget)
            .where(Budget.user_id == current_user.id, Budget.period == period)
            .options(joinedload(Budget.category))
        )
    )
    budgets.sort(key=lambda budget: (budget.category_id is not None, budget.id))

    spent_map = spending_by_category(current_user.id, start, end)
    total_spent = sum(spent_map.values(), Decimal("0"))

    rows = []
    for budget in budgets:
        spent = (
            total_spent
            if budget.category_id is None
            else spent_map.get(budget.category_id, Decimal("0"))
        )
        limit = budget.amount_limit or Decimal("0")
        percent = float(spent / limit * 100) if limit else 0.0
        rows.append(
            {
                "budget": budget,
                "spent": spent,
                "remaining": limit - spent,
                "percent": percent,
                "bar_percent": min(max(percent, 0), 100),
                "level": "danger" if percent >= 100 else ("warning" if percent >= 80 else "primary"),
            }
        )

    total_limit = sum((budget.amount_limit for budget in budgets), Decimal("0"))
    warnings = [row for row in rows if row["percent"] >= 80]

    return render_template(
        "budgets/index.html",
        period=period,
        rows=rows,
        total_limit=total_limit,
        total_spent=total_spent,
        warnings=warnings,
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = BudgetForm()
    categories = expense_categories()
    prepare_choices(form, categories)

    if request.method == "GET":
        form.period.data = request.args.get("period") or current_period()
        form.category_id.data = 0

    if form.validate_on_submit():
        category_id = form.category_id.data or None
        if not resolve_category(form):
            pass
        elif find_duplicate(category_id, form.period.data) is not None:
            form.period.errors.append(
                "Đã có ngân sách cho danh mục này trong tháng đã chọn."
            )
        else:
            db.session.add(
                Budget(
                    user_id=current_user.id,
                    category_id=category_id,
                    period=form.period.data,
                    amount_limit=form.amount_limit.data,
                )
            )
            db.session.commit()
            flash("Đã đặt ngân sách thành công.", "success")
            return redirect(url_for("budgets.index", period=form.period.data))

    return render_template(
        "budgets/form.html", form=form, categories=categories, budget=None
    )


@bp.route("/<int:budget_id>/edit", methods=["GET", "POST"])
@login_required
def edit(budget_id: int):
    budget = own_budget_or_404(budget_id)
    form = BudgetForm(obj=budget)
    categories = expense_categories()
    prepare_choices(form, categories)

    if request.method == "GET" and budget.category_id is None:
        form.category_id.data = 0

    if form.validate_on_submit():
        category_id = form.category_id.data or None
        if not resolve_category(form):
            pass
        elif find_duplicate(category_id, form.period.data, exclude_id=budget.id) is not None:
            form.period.errors.append(
                "Đã có ngân sách cho danh mục này trong tháng đã chọn."
            )
        else:
            budget.category_id = category_id
            budget.period = form.period.data
            budget.amount_limit = form.amount_limit.data
            db.session.commit()
            flash("Đã cập nhật ngân sách thành công.", "success")
            return redirect(url_for("budgets.index", period=budget.period))

    return render_template(
        "budgets/form.html", form=form, categories=categories, budget=budget
    )


@bp.post("/<int:budget_id>/delete")
@login_required
def delete(budget_id: int):
    budget = own_budget_or_404(budget_id)
    period = budget.period
    db.session.delete(budget)
    db.session.commit()
    flash("Đã xoá ngân sách thành công.", "success")
    return redirect(url_for("budgets.index", period=period))
