"""Nhập giao dịch từ tệp CSV (sao kê ngân hàng hoặc file Excel lưu dạng CSV).

Quy ước:
- Dòng đầu là tiêu đề; chấp nhận cả tên cột tiếng Việt lẫn tiếng Anh.
- Cột bắt buộc: ngày, loại, danh mục, số tiền.
- Dòng lỗi không làm hỏng cả tệp: các dòng hợp lệ vẫn được nhập,
  danh sách lỗi được trả về để hiển thị theo số dòng.
"""

import csv
import io
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

MAX_IMPORT_ROWS = 1000

HEADER_ALIASES = {
    "date": {
        "date",
        "ngay",
        "ngay giao dich",
        "ngay phat sinh",
        "occurred at",
        "occurredat",
    },
    "type": {
        "type",
        "loai",
        "loai giao dich",
        "transaction type",
        "transactiontype",
    },
    "category": {
        "category",
        "category name",
        "danh muc",
        "ten danh muc",
    },
    "amount": {
        "amount",
        "so tien",
        "gia tri",
        "value",
    },
    "note": {
        "note",
        "ghi chu",
        "dien giai",
        "description",
        "noi dung",
    },
    "payment_method": {
        "payment",
        "payment method",
        "phuong thuc",
        "phuong thuc thanh toan",
        "hinh thuc thanh toan",
    },
}

TYPE_ALIASES = {
    "income": "income",
    "thu": "income",
    "thu nhap": "income",
    "thunhap": "income",
    "+": "income",
    "expense": "expense",
    "chi": "expense",
    "chi tieu": "expense",
    "chitieu": "expense",
    "-": "expense",
}

PAYMENT_ALIASES = {
    "cash": "cash",
    "tien mat": "cash",
    "tm": "cash",
    "bank": "bank",
    "chuyen khoan": "bank",
    "ck": "bank",
    "card": "card",
    "the": "card",
    "the tin dung": "card",
    "ewallet": "ewallet",
    "vi dien tu": "ewallet",
    "vi": "ewallet",
    "momo": "ewallet",
    "zalopay": "ewallet",
}

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%Y/%m/%d")


def normalize_text(value: str | None) -> str:
    """Bỏ dấu, gộp khoảng trắng, chữ thường — dùng để so khớp linh hoạt."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFD", str(value))
    without_accents = "".join(
        char for char in decomposed if unicodedata.category(char) != "Mn"
    )
    without_accents = without_accents.replace("đ", "d").replace("Đ", "D")
    return re.sub(r"\s+", " ", without_accents).strip().casefold()


def decode_csv(raw: bytes) -> str:
    """Giải mã file CSV: ưu tiên UTF-8 (có/không BOM), sau đó CP1258 của Excel."""
    for encoding in ("utf-8-sig", "utf-8", "cp1258"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(
        "Không đọc được tệp CSV. Hãy lưu lại với mã hoá UTF-8 hoặc CP1258."
    )


def parse_amount(raw: str) -> Decimal:
    """'1.250.000', '1,250,000', '50000,50' -> Decimal. Không dùng float."""
    text = (raw or "").strip()
    if not text:
        raise ValueError("Số tiền trống.")

    negative = text.startswith("-") or (text.startswith("(") and text.endswith(")"))
    cleaned = re.sub(r"[^\d.,]", "", text)
    if not cleaned:
        raise ValueError(f"Số tiền không hợp lệ: {raw!r}.")

    decimal_position = None
    last_separator = max(cleaned.rfind("."), cleaned.rfind(","))
    if last_separator != -1:
        separator = cleaned[last_separator]
        tail = cleaned[last_separator + 1 :]
        # Dấu phân cách cuối cùng đứng trước 1–2 chữ số => phần thập phân.
        if 1 <= len(tail) <= 2 and separator not in tail:
            decimal_position = last_separator

    if decimal_position is None:
        normalized = re.sub(r"[.,]", "", cleaned)
    else:
        whole = re.sub(r"[.,]", "", cleaned[:decimal_position])
        fraction = cleaned[decimal_position + 1 :]
        normalized = f"{whole}.{fraction}"

    try:
        amount = Decimal(normalized).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Số tiền không hợp lệ: {raw!r}.") from exc

    if negative:
        amount = -amount
    if amount <= 0:
        raise ValueError("Số tiền phải lớn hơn 0.")
    return amount


def parse_date(raw: str) -> date:
    text = (raw or "").strip()
    if not text:
        raise ValueError("Ngày trống.")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Ngày không hợp lệ: {raw!r} (dùng YYYY-MM-DD hoặc DD/MM/YYYY).")


def parse_type(raw: str) -> str:
    key = normalize_text(raw)
    if key not in TYPE_ALIASES:
        raise ValueError(
            f"Loại giao dịch không hợp lệ: {raw!r} (dùng thu/chi hoặc income/expense)."
        )
    return TYPE_ALIASES[key]


def parse_payment(raw: str | None) -> str:
    key = normalize_text(raw)
    if not key:
        return "cash"
    if key not in PAYMENT_ALIASES:
        raise ValueError(
            f"Phương thức thanh toán không hợp lệ: {raw!r} "
            "(cash, bank, card, ewallet)."
        )
    return PAYMENT_ALIASES[key]


def resolve_columns(fieldnames) -> dict[str, str]:
    """Trả về {tên chuẩn: tên cột thực tế}; raise ValueError nếu thiếu cột."""
    actual = {}
    for name in fieldnames or []:
        normalized = normalize_text(name).replace("_", " ")
        for canonical, aliases in HEADER_ALIASES.items():
            if canonical not in actual and normalized in aliases:
                actual[canonical] = name
                break

    missing = [
        title
        for key, title in (
            ("date", "ngày"),
            ("type", "loại"),
            ("category", "danh mục"),
            ("amount", "số tiền"),
        )
        if key not in actual
    ]
    if missing:
        raise ValueError(
            "Thiếu cột bắt buộc: " + ", ".join(missing) + "."
        )
    return actual


def category_index(categories):
    """{(type, tên chuẩn hoá): id}; danh mục của user ghi đè danh mục mặc định."""
    index = {}
    for category in sorted(categories, key=lambda item: item.user_id is None):
        index[(category.type, normalize_text(category.name))] = category.id
    return index


def import_transactions(text: str, category_map: dict) -> dict:
    """Phân tích và trả về dữ liệu hợp lệ + lỗi theo dòng (không ghi CSDL)."""
    reader = csv.DictReader(io.StringIO(text))
    columns = resolve_columns(reader.fieldnames)

    rows = []
    errors = []
    data_rows = 0
    created = 0

    for record in reader:
        if all(not (value or "").strip() for value in record.values()):
            continue

        data_rows += 1
        line_number = reader.line_num
        if data_rows > MAX_IMPORT_ROWS:
            errors.append(
                (
                    line_number,
                    f"Tệp vượt quá {MAX_IMPORT_ROWS} dòng dữ liệu, phần còn lại bị bỏ qua.",
                )
            )
            break

        try:
            occurred_at = parse_date(record.get(columns["date"], ""))
            type_ = parse_type(record.get(columns["type"], ""))
            category_name = (record.get(columns["category"], "") or "").strip()
            if not category_name:
                raise ValueError("Danh mục trống.")
            category_id = category_map.get((type_, normalize_text(category_name)))
            if category_id is None:
                kind = "thu" if type_ == "income" else "chi"
                raise ValueError(
                    f"Không tìm thấy danh mục {kind} “{category_name}”."
                )
            amount = parse_amount(record.get(columns["amount"], ""))
            payment_method = parse_payment(
                record.get(columns.get("payment_method", ""), "")
            )
            note = (record.get(columns.get("note", ""), "") or "").strip()[:255]
        except ValueError as error:
            errors.append((line_number, str(error)))
            continue

        rows.append(
            {
                "occurred_at": occurred_at,
                "type": type_,
                "category_id": category_id,
                "amount": amount,
                "payment_method": payment_method,
                "note": note or None,
            }
        )
        created += 1

    return {
        "rows": rows,
        "errors": errors,
        "total": data_rows,
        "created": created,
    }
