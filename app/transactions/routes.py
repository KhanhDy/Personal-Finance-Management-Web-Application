"""Route CRUD giao dịch: danh sách, lọc, thêm, sửa, xoá, nhập CSV."""

from flask import (
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, Transaction
from ..utils import parse_date
from . import bp
from .forms import CSVImportForm, TransactionForm
from .importer import category_index, decode_csv, import_transactions

MAX_CSV_BYTES = 2 * 1024 * 1024

CSV_TEMPLATE = (
    "Ngày,Loại,Danh mục,Số tiền,Ghi chú,Phương thức\n"
    "2026-11-01,expense,Ăn uống,50000,Ăn trưa,cash\n"
    "2026-11-02,expense,Di chuyển,\"1.250.000\",Xăng xe,bank\n"
    "2026-11-05,income,Lương,15000000,Lương tháng 11,bank\n"
)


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


def prepare_choices(form: TransactionForm, categories) -> None:
    form.category_id.choices = [(0, "— Chọn danh mục —")] + [
        (
            category.id,
            f"{'Thu' if category.type == 'income' else 'Chi'} · {category.name}",
        )
        for category in categories
    ]


def own_transaction_or_404(transaction_id: int) -> Transaction:
    transaction = db.session.get(Transaction, transaction_id)
    if transaction is None or transaction.user_id != current_user.id:
        abort(404)
    return transaction


def validate_category(form: TransactionForm) -> bool:
    category = db.session.get(Category, form.category_id.data or 0)
    if (
        category is None
        or category.user_id not in (None, current_user.id)
        or category.type != form.type.data
    ):
        form.category_id.errors.append("Danh mục không hợp lệ cho loại giao dịch.")
        return False
    return True


@bp.get("")
@login_required
def index():
    from_date = parse_date(request.args.get("from"))
    to_date = parse_date(request.args.get("to"))
    category_id = request.args.get("category", type=int)
    type_ = request.args.get("type")
    if type_ not in ("income", "expense"):
        type_ = None
    keyword = (request.args.get("q") or "").strip()

    conditions = [Transaction.user_id == current_user.id]
    if from_date:
        conditions.append(Transaction.occurred_at >= from_date)
    if to_date:
        conditions.append(Transaction.occurred_at <= to_date)
    if category_id:
        conditions.append(Transaction.category_id == category_id)
    if type_:
        conditions.append(Transaction.type == type_)
    if keyword:
        conditions.append(Transaction.note.ilike(f"%{keyword}%"))

    page = request.args.get("page", 1, type=int) or 1
    stmt = (
        select(Transaction)
        .where(*conditions)
        .options(joinedload(Transaction.category))
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
    )
    pagination = db.paginate(
        stmt,
        page=page,
        per_page=current_app.config["TRANSACTIONS_PER_PAGE"],
        error_out=False,
    )

    income_total = db.session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            *conditions, Transaction.type == "income"
        )
    )
    expense_total = db.session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            *conditions, Transaction.type == "expense"
        )
    )

    query_args = {key: value for key, value in request.args.items() if key != "page"}
    return render_template(
        "transactions/index.html",
        pagination=pagination,
        categories=visible_categories(),
        income_total=income_total or 0,
        expense_total=expense_total or 0,
        query_args=query_args,
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = TransactionForm()
    categories = visible_categories()
    prepare_choices(form, categories)

    if form.validate_on_submit():
        if validate_category(form):
            transaction = Transaction(
                user_id=current_user.id,
                category_id=form.category_id.data,
                type=form.type.data,
                amount=form.amount.data,
                occurred_at=form.occurred_at.data,
                payment_method=form.payment_method.data,
                note=(form.note.data or "").strip() or None,
            )
            db.session.add(transaction)
            db.session.commit()
            flash("Đã thêm giao dịch thành công.", "success")
            return redirect(url_for("transactions.index"))

    return render_template(
        "transactions/form.html", form=form, categories=categories, title="Thêm giao dịch"
    )


@bp.get("/import/template.csv")
@login_required
def import_template():
    """Tệp CSV mẫu, có BOM để Excel mở đúng tiếng Việt."""
    return Response(
        CSV_TEMPLATE.encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="mau-nhap-giao-dich.csv"'
        },
    )


@bp.route("/import", methods=["GET", "POST"])
@login_required
def import_csv():
    form = CSVImportForm()
    result = None

    if form.validate_on_submit():
        raw = form.file.data.read()
        if len(raw) > MAX_CSV_BYTES:
            form.file.errors.append("Tệp CSV không được vượt quá 2 MB.")
        else:
            try:
                text = decode_csv(raw)
                mapping = category_index(visible_categories())
                result = import_transactions(text, mapping)
            except ValueError as error:
                form.file.errors.append(str(error))
            else:
                for row in result["rows"]:
                    db.session.add(Transaction(user_id=current_user.id, **row))
                db.session.commit()
                flash(
                    f"Đã nhập {result['created']} giao dịch từ CSV. "
                    f"Có {len(result['errors'])} dòng lỗi.",
                    "success" if result["created"] else "warning",
                )

    return render_template("transactions/import.html", form=form, result=result)


@bp.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit(transaction_id: int):
    transaction = own_transaction_or_404(transaction_id)
    form = TransactionForm(obj=transaction)
    categories = visible_categories()
    prepare_choices(form, categories)

    if form.validate_on_submit():
        if validate_category(form):
            transaction.category_id = form.category_id.data
            transaction.type = form.type.data
            transaction.amount = form.amount.data
            transaction.occurred_at = form.occurred_at.data
            transaction.payment_method = form.payment_method.data
            transaction.note = (form.note.data or "").strip() or None
            db.session.commit()
            flash("Đã cập nhật giao dịch thành công.", "success")
            return redirect(url_for("transactions.index"))

    return render_template(
        "transactions/form.html",
        form=form,
        categories=categories,
        title="Sửa giao dịch",
        transaction=transaction,
    )


@bp.post("/<int:transaction_id>/delete")
@login_required
def delete(transaction_id: int):
    transaction = own_transaction_or_404(transaction_id)
    db.session.delete(transaction)
    db.session.commit()
    flash("Đã xoá giao dịch thành công.", "success")
    return redirect(url_for("transactions.index"))
