"""Sinh báo cáo bài tập lớn (Word) từ code và kết quả kiểm thử hiện tại.

Chạy:
    .\\.venv\\Scripts\\python.exe docs\\build_bao_cao.py
Kết quả:
    docs\\BaoCao_BTL_QuanLyChiTieu.docx
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from build_docs import (
    add_page_number,
    apply_style_font,
    body,
    bullet,
    heading,
    make_table,
    set_run_font,
)

BASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = BASE_DIR / "screenshots"
WIREFRAME_DIR = BASE_DIR / "wireframes"
OUTPUT = BASE_DIR / "BaoCao_BTL_QuanLyChiTieu.docx"


def page_break(doc):
    doc.add_page_break()


def center(doc, text, size=12, bold=False, italic=False, space_after=6):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(space_after)
    set_run_font(paragraph.add_run(text), size, bold, italic)


def picture(doc, path, caption, width=16):
    if not path.exists():
        raise FileNotFoundError(f"Thiếu ảnh: {path}")
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.add_run().add_picture(str(path), width=Cm(width))

    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    set_run_font(cap.add_run(caption), 10.5, italic=True)


def code(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.6)
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)
    return paragraph


def cover(doc):
    center(doc, "BỘ CÔNG THƯƠNG", 13, bold=True, space_after=2)
    center(doc, "TRƯỜNG ĐẠI HỌC CÔNG NGHIỆP HÀ NỘI", 14, bold=True, space_after=30)
    center(doc, "BÁO CÁO BÀI TẬP LỚN", 20, bold=True, space_after=10)
    center(doc, "MÔN: LẬP TRÌNH PYTHON", 14, bold=True, space_after=40)
    center(doc, "ĐỀ TÀI", 13, bold=True, space_after=8)
    center(
        doc,
        "XÂY DỰNG ỨNG DỤNG WEB QUẢN LÝ CHI TIÊU CÁ NHÂN",
        17,
        bold=True,
        space_after=50,
    )

    for label in (
        "Giảng viên hướng dẫn: ..............................................",
        "Sinh viên thực hiện: ................................................",
        "Mã số sinh viên: .....................................................",
        "Nhóm/Lớp: ...............................................................",
    ):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(8)
        set_run_font(paragraph.add_run(label), 12)

    for _ in range(4):
        doc.add_paragraph()
    center(doc, "Hà Nội, tháng 11 năm 2026", 12, italic=True)
    page_break(doc)


def contents(doc):
    heading(doc, "MỤC LỤC", 1)
    items = [
        "Mở đầu",
        "Chương 1. Cơ sở lý thuyết và công nghệ",
        "Chương 2. Phân tích và thiết kế hệ thống",
        "Chương 3. Triển khai ứng dụng",
        "Chương 4. Kiểm thử và đánh giá",
        "Chương 5. Kết luận và hướng phát triển",
        "Tài liệu tham khảo",
        "Phụ lục: Hướng dẫn cài đặt và chạy",
    ]
    for item in items:
        body(doc, item, space_after=4)
    page_break(doc)


def chapter_intro(doc):
    heading(doc, "MỞ ĐẦU", 1)
    heading(doc, "1. Lý do chọn đề tài", 2)
    body(
        doc,
        "Quản lý chi tiêu cá nhân là nhu cầu thiết thực của sinh viên và người đi làm. "
        "Việc ghi chép thủ công bằng sổ hoặc bảng tính dễ sai sót, khó tổng hợp theo tháng "
        "và khó đối chiếu khi số lượng giao dịch tăng. Một ứng dụng web nhỏ gọn có thể giải "
        "quyết các vấn đề này với chi phí thấp, đồng thời là bài tập tổng hợp phù hợp để vận "
        "dụng kiến thức Python, cơ sở dữ liệu, lập trình web và kiểm thử tự động.",
    )
    heading(doc, "2. Mục tiêu của đề tài", 2)
    bullet(doc, "Xây dựng ứng dụng web cho phép mỗi người dùng quản lý thu/chi của riêng mình.")
    bullet(doc, "Thiết kế cơ sở dữ liệu chuẩn hoá, dùng Decimal cho tiền và kiểm soát quyền truy cập dữ liệu.")
    bullet(doc, "Cung cấp dashboard, biểu đồ, báo cáo Excel và ngân sách theo tháng.")
    bullet(doc, "Bổ sung nhập CSV và giao dịch định kỳ để giảm thao tác nhập tay.")
    bullet(doc, "Kiểm thử tự động bằng pytest, mục tiêu độ phủ từ 60% trở lên.")
    heading(doc, "3. Phạm vi", 2)
    body(
        doc,
        "Ứng dụng chạy trên trình duyệt, dữ liệu lưu trong MySQL 8. Phạm vi gồm 7 chức năng "
        "bắt buộc của bài tập lớn: tài khoản, danh mục, giao dịch, dashboard, báo cáo, ngân sách "
        "và phân quyền dữ liệu. Các chức năng nâng cao đã hoàn thành gồm import CSV, export Excel, "
        "giao dịch định kỳ và dark mode. Đồng bộ ngân hàng thật, OCR hoá đơn và ứng dụng mobile "
        "native nằm ngoài phạm vi.",
    )
    heading(doc, "4. Bố cục báo cáo", 2)
    body(
        doc,
        "Báo cáo gồm 5 chương: cơ sở lý thuyết và công nghệ; phân tích – thiết kế; triển khai; "
        "kiểm thử – đánh giá; kết luận và hướng phát triển. Phần phụ lục trình bày lệnh cài đặt, "
        "tạo dữ liệu demo và chạy ứng dụng.",
    )
    page_break(doc)


def chapter_tech(doc):
    heading(doc, "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ", 1)
    heading(doc, "1.1. Kiến trúc tổng thể", 2)
    body(
        doc,
        "Ứng dụng theo mô hình MVC trên nền Flask, sử dụng application factory để tránh import vòng "
        "và thuận tiện tạo cấu hình riêng cho kiểm thử. Các thành phần chính:",
    )
    bullet(doc, "Blueprints: auth, main, categories, transactions, budgets, recurring, reports, api.")
    bullet(doc, "Tầng dữ liệu: SQLAlchemy 2 + Flask-SQLAlchemy; migration bằng Flask-Migrate/Alembic.")
    bullet(doc, "Giao diện: Jinja2 + Bootstrap 5 + Bootstrap Icons; biểu đồ bằng Chart.js 4.")
    bullet(doc, "Kiểm thử: pytest với SQLite in-memory, không phụ thuộc MySQL khi chạy test.")

    heading(doc, "1.2. Công nghệ sử dụng", 2)
    make_table(
        doc,
        ["Thành phần", "Công nghệ", "Vai trò"],
        [
            ["Ngôn ngữ", "Python 3.13", "Ngôn ngữ chính của ứng dụng"],
            ["Web framework", "Flask 3", "Định tuyến, request/response, blueprint"],
            ["ORM", "SQLAlchemy 2 / Flask-SQLAlchemy 3.1", "Ánh xạ bảng, truy vấn an toàn"],
            ["CSDL", "MySQL 8 (PyMySQL)", "Lưu dữ liệu thật; utf8mb4, InnoDB"],
            ["Migration", "Flask-Migrate / Alembic", "Quản lý thay đổi schema"],
            ["Form & CSRF", "Flask-WTF / WTForms", "Validate, chống CSRF"],
            ["Đăng nhập", "Flask-Login + Werkzeug", "Session, hash mật khẩu"],
            ["Giao diện", "Jinja2 + Bootstrap 5", "Template, responsive"],
            ["Biểu đồ", "Chart.js 4", "Tròn, cột, đường từ JSON API"],
            ["Kiểm thử", "pytest + pytest-cov", "Test tự động và đo coverage"],
        ],
        widths=[3.4, 5.6, 7.0],
        font_size=10,
    )

    heading(doc, "1.3. Quy ước kỹ thuật quan trọng", 2)
    bullet(doc, "Tiền dùng Numeric(14,2) và Decimal ở Python; tổng hợp bằng SQL func.sum, không dùng float.")
    bullet(doc, "Mọi truy vấn nghiệp vụ đều lọc user_id = current_user.id để chống IDOR.")
    bullet(doc, "Xoá danh mục bị chặn nếu còn giao dịch hoặc mẫu định kỳ tham chiếu.")
    bullet(doc, "Kiểm tra số tiền ở form trước khi ghi vì MySQL trả OperationalError 3819 khi vi phạm CHECK.")
    bullet(doc, "Giao dịch định kỳ dùng last_run để bảo đảm mỗi kỳ chỉ sinh một lần.")
    page_break(doc)


def chapter_design(doc):
    heading(doc, "CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG", 1)
    heading(doc, "2.1. Yêu cầu chức năng", 2)
    make_table(
        doc,
        ["Nhóm", "Chức năng", "Mức"],
        [
            ["Tài khoản", "Đăng ký, đăng nhập, đăng xuất, đổi mật khẩu", "Bắt buộc"],
            ["Danh mục", "CRUD danh mục thu/chi, 11 danh mục mặc định", "Bắt buộc"],
            ["Giao dịch", "CRUD, lọc, tìm kiếm, phân trang", "Bắt buộc"],
            ["Tổng quan", "KPI tháng, top danh mục, giao dịch gần nhất", "Bắt buộc"],
            ["Báo cáo", "Biểu đồ, bảng tổng hợp, chọn khoảng ngày", "Bắt buộc"],
            ["Ngân sách", "Hạn mức tháng, cảnh báo 80% và 100%", "Bắt buộc"],
            ["Phân quyền", "Tách dữ liệu theo user, chặn IDOR", "Bắt buộc"],
            ["Nhập CSV", "Nhập hàng loạt, báo lỗi từng dòng", "Nâng cao"],
            ["Định kỳ", "Mẫu thu/chi lặp lại, tự sinh đến hạn", "Nâng cao"],
            ["Dark mode", "Chuyển sáng/tối, lưu lựa chọn", "Nâng cao"],
        ],
        widths=[3.2, 9.6, 3.2],
        font_size=10,
    )

    heading(doc, "2.2. Tác nhân và use case", 2)
    bullet(doc, "Guest: đăng ký, đăng nhập.")
    bullet(doc, "User: quản lý danh mục, giao dịch, ngân sách, xem báo cáo, nhập CSV, cấu hình định kỳ.")
    body(
        doc,
        "Mỗi User chỉ thao tác trên dữ liệu của mình. Các route nghiệp vụ đều dùng @login_required; "
        "khi truy cập bản ghi không thuộc sở hữu, hệ thống trả 404 thay vì lộ sự tồn tại của bản ghi.",
    )

    heading(doc, "2.3. Thiết kế cơ sở dữ liệu", 2)
    body(
        doc,
        "CSDL gồm 5 bảng nghiệp vụ. Quan hệ chính: User 1–N Category/Transaction/Budget/Recurring; "
        "Category 1–N Transaction/Budget/Recurring. Bảng budgets cho phép category_id NULL để biểu diễn "
        "ngân sách tổng; bảng recurring_transactions lưu mẫu định kỳ và ngày sinh gần nhất.",
    )
    make_table(
        doc,
        ["Bảng", "Cột chính", "Ràng buộc"],
        [
            ["users", "id, username, email, password_hash, currency", "UNIQUE username/email"],
            ["categories", "id, user_id, name, type, icon, color", "UNIQUE(user_id,name,type); CHECK type"],
            ["transactions", "id, user_id, category_id, type, amount, occurred_at", "CHECK amount>0; FK; index"],
            ["budgets", "id, user_id, category_id, period, amount_limit", "UNIQUE(user,category,period)"],
            ["recurring_transactions", "id, user_id, category_id, day_of_month, start_date, last_run", "CHECK 1..28; index"],
        ],
        widths=[4.2, 8.2, 4.2],
        font_size=9.5,
    )

    heading(doc, "2.4. Route map", 2)
    make_table(
        doc,
        ["Method", "URL", "Chức năng"],
        [
            ["GET/POST", "/auth/register, /auth/login", "Đăng ký / đăng nhập"],
            ["POST", "/auth/logout", "Đăng xuất"],
            ["GET", "/", "Dashboard tháng hiện tại"],
            ["GET", "/transactions", "Danh sách, lọc, phân trang"],
            ["GET/POST", "/transactions/new", "Thêm giao dịch"],
            ["GET/POST", "/transactions/<id>/edit", "Sửa giao dịch"],
            ["POST", "/transactions/<id>/delete", "Xoá giao dịch"],
            ["GET/POST", "/transactions/import", "Nhập CSV"],
            ["GET/POST", "/categories", "CRUD danh mục"],
            ["GET/POST", "/budgets", "CRUD ngân sách"],
            ["GET/POST", "/recurring", "CRUD mẫu định kỳ"],
            ["POST", "/recurring/run", "Sinh giao dịch định kỳ"],
            ["GET", "/reports", "Báo cáo và biểu đồ"],
            ["GET", "/reports/export.xlsx", "Xuất Excel"],
            ["GET", "/api/stats/*", "JSON cho Chart.js"],
        ],
        widths=[2.4, 7.0, 6.8],
        font_size=9.5,
    )

    heading(doc, "2.5. Giao diện các màn hình chính", 2)
    body(
        doc,
        "Các ảnh dưới đây được chụp trực tiếp từ ứng dụng với dữ liệu demo 3 tháng. Giao diện dùng "
        "sidebar cố định, thanh KPI, bảng dữ liệu responsive và biểu đồ Chart.js.",
    )
    screens = [
        ("01-dashboard.png", "Hình 2.1. Dashboard tổng quan tháng hiện tại"),
        ("02-transactions.png", "Hình 2.2. Danh sách giao dịch kèm bộ lọc và phân trang"),
        ("08-transaction-form.png", "Hình 2.3. Form thêm giao dịch"),
        ("03-import.png", "Hình 2.4. Màn hình nhập giao dịch từ CSV"),
        ("04-budgets.png", "Hình 2.5. Ngân sách tháng và cảnh báo vượt hạn mức"),
        ("05-recurring.png", "Hình 2.6. Quản lý giao dịch định kỳ"),
        ("06-reports.png", "Hình 2.7. Báo cáo có biểu đồ và bảng tổng hợp"),
        ("07-dark-mode.png", "Hình 2.8. Giao diện dark mode"),
    ]
    for filename, caption in screens:
        picture(doc, SCREENSHOT_DIR / filename, caption)
    page_break(doc)


def chapter_impl(doc):
    heading(doc, "CHƯƠNG 3. TRIỂN KHAI ỨNG DỤNG", 1)
    heading(doc, "3.1. Cấu trúc mã nguồn", 2)
    code(
        doc,
        "btl/\n"
        "├─ run.py, wsgi.py, Procfile\n"
        "├─ app/\n"
        "│  ├─ __init__.py, config.py, extensions.py, models.py\n"
        "│  ├─ defaults.py, stats.py, recurring_core.py, cli.py, utils.py\n"
        "│  ├─ auth/ main/ categories/ transactions/ budgets/ recurring/ reports/ api/\n"
        "│  ├─ transactions/importer.py\n"
        "│  ├─ templates/ static/\n"
        "├─ migrations/versions/ (2 revision)\n"
        "├─ sql/schema_mysql.sql\n"
        "└─ tests/ (109 test)",
    )

    heading(doc, "3.2. Xác thực và phân quyền", 2)
    body(
        doc,
        "Mật khẩu được hash bằng generate_password_hash của Werkzeug. Flask-Login quản lý session; "
        "user_loader đọc lại User từ id. Form đăng ký kiểm tra trùng username/email, độ dài mật khẩu; "
        "sau khi tạo user, hệ thống seed 11 danh mục mặc định trong cùng transaction. Các blueprint "
        "nghiệp vụ đều yêu cầu đăng nhập và mọi truy vấn đều có điều kiện user_id.",
    )

    heading(doc, "3.3. Giao dịch và danh mục", 2)
    body(
        doc,
        "Giao dịch lưu số tiền Decimal, loại thu/chi, danh mục, ngày, phương thức và ghi chú. Form "
        "kiểm tra số tiền > 0 và danh mục phải thuộc người dùng hoặc là danh mục mặc định, đúng loại "
        "thu/chi. Danh sách hỗ trợ lọc theo khoảng ngày, danh mục, loại và từ khoá ghi chú; sắp xếp "
        "theo ngày giảm dần và phân trang 20 dòng. Thao tác thêm/sửa/xoá theo mẫu PRG kèm flash message.",
    )

    heading(doc, "3.4. Dashboard, báo cáo và biểu đồ", 2)
    body(
        doc,
        "Dashboard tính tổng thu, tổng chi, số dư và số giao dịch của tháng bằng truy vấn aggregate; "
        "lấy top 5 danh mục chi và 5 giao dịch gần nhất. Trang báo cáo dùng chung module stats.py để "
        "tính tổng, cơ cấu theo danh mục và chuỗi theo tháng/ngày. Ba endpoint JSON trả labels/values/"
        "colors cho Chart.js. Xuất Excel dùng openpyxl, gồm phần tổng hợp và bảng chi tiết giao dịch.",
    )

    heading(doc, "3.5. Ngân sách", 2)
    body(
        doc,
        "Ngân sách gắn với kỳ YYYY-MM, có thể là ngân sách tổng (category_id NULL) hoặc theo danh mục. "
        "Hệ thống tính số đã chi bằng một truy vấn GROUP BY, sau đó tính phần trăm và chọn màu thanh "
        "tiến độ: xanh dưới 80%, vàng từ 80%, đỏ từ 100%. Ràng buộc UNIQUE ngăn tạo trùng ngân sách "
        "cho cùng danh mục trong một tháng.",
    )

    heading(doc, "3.6. Nhập giao dịch từ CSV", 2)
    body(
        doc,
        "Module transactions/importer.py đọc CSV bằng thư viện chuẩn, hỗ trợ UTF-8/CP1258 và nhận "
        "tiêu đề tiếng Việt hoặc tiếng Anh. Bộ phân tích chuẩn hoá dấu, nhận nhiều định dạng ngày và "
        "số tiền kiểu Việt Nam (1.250.000), sau đó đối chiếu danh mục theo tên và loại. Dòng hợp lệ "
        "được ghi, dòng lỗi được trả về kèm số dòng; giới hạn 2 MB và 1.000 dòng để tránh tải nặng.",
    )

    heading(doc, "3.7. Giao dịch định kỳ", 2)
    body(
        doc,
        "Bảng recurring_transactions lưu mẫu giao dịch, ngày sinh trong tháng (1–28), ngày bắt đầu/"
        "kết thúc và last_run. Khi mở Tổng quan, trang Định kỳ hoặc chạy CLI, hệ thống sinh các kỳ "
        "đến hạn còn thiếu, cập nhật last_run và commit một lần. Nhờ vậy mở lại trang không tạo trùng. "
        "Có thể tắt mẫu bằng is_active hoặc xoá mẫu mà vẫn giữ các giao dịch đã sinh.",
    )

    heading(doc, "3.8. Giao diện và dark mode", 2)
    body(
        doc,
        "Giao diện dùng biến CSS cho màu nền, chữ và viền; thuộc tính data-bs-theme của Bootstrap 5.3 "
        "điều khiển chế độ sáng/tối. Lựa chọn được lưu trong localStorage và áp dụng sớm trong thẻ head "
        "để tránh nháy trắng. Sidebar responsive, trên mobile chuyển thành menu trượt với backdrop.",
    )
    page_break(doc)


def chapter_tests(doc):
    heading(doc, "CHƯƠNG 4. KIỂM THỬ VÀ ĐÁNH GIÁ", 1)
    heading(doc, "4.1. Chiến lược kiểm thử", 2)
    body(
        doc,
        "Bộ test dùng pytest, fixture tạo application với TestConfig (SQLite in-memory, tắt CSRF). "
        "Các fixture cung cấp client, user thường, user thứ hai, danh mục thu/chi và client đã đăng nhập. "
        "Mỗi test chạy trên CSDL sạch, gồm kiểm thử route, form, API JSON, phân quyền và các module thuần.",
    )
    body(doc, "Lệnh chạy:")
    code(doc, ".\\\\.venv\\\\Scripts\\\\python.exe -m pytest\n"
              ".\\\\.venv\\\\Scripts\\\\python.exe -m pytest --cov=app --cov-report=term-missing")
    body(doc, "Kết quả hiện tại: 109 test pass, độ phủ 93% (mục tiêu ≥ 60%).")

    heading(doc, "4.2. Độ phủ theo module", 2)
    make_table(
        doc,
        ["Module", "Coverage", "Ghi chú"],
        [
            ["app/models.py", "94%", "Model, quan hệ, ràng buộc"],
            ["app/auth", "89–100%", "Đăng ký, đăng nhập, đổi mật khẩu"],
            ["app/transactions", "91–100%", "CRUD, lọc, import CSV"],
            ["app/budgets", "82–100%", "CRUD, tính % và cảnh báo"],
            ["app/reports + stats", "98–100%", "Báo cáo, API, Excel"],
            ["app/recurring", "76–96%", "CRUD và sinh giao dịch định kỳ"],
            ["app/cli.py", "99%", "seed-demo và run-recurring"],
            ["Tổng", "93%", "1.346 statement"],
        ],
        widths=[6.0, 3.0, 7.0],
        font_size=10,
    )

    heading(doc, "4.3. Bảng kiểm thử chức năng", 2)
    make_table(
        doc,
        ["STT", "Tình huống", "Kết quả mong đợi", "Kết quả"],
        [
            ["1", "Thêm chi 50.000đ, Ăn uống, hôm nay", "Tổng chi tăng 50.000, giao dịch ở đầu danh sách", "Đạt"],
            ["2", "Sửa giao dịch của user khác qua URL", "Trả 404, không lộ dữ liệu", "Đạt"],
            ["3", "Ngân sách 1.000.000, đã chi 850.000", "Thanh tiến độ vàng, cảnh báo 85%", "Đạt"],
            ["4", "Chi vượt 100% ngân sách", "Thanh đỏ và cảnh báo vượt hạn mức", "Đạt"],
            ["5", "Xoá danh mục còn giao dịch", "Bị chặn kèm thông báo", "Đạt"],
            ["6", "Lọc 01/11–30/11", "Chỉ hiện giao dịch trong khoảng", "Đạt"],
            ["7", "Nhập CSV có 2 dòng đúng, 1 dòng sai tiền", "Tạo 2 giao dịch, báo lỗi đúng dòng", "Đạt"],
            ["8", "Nhập CSV dùng danh mục user khác", "Báo lỗi, không tạo giao dịch", "Đạt"],
            ["9", "Mở trang Định kỳ có mẫu đến hạn", "Sinh đúng một giao dịch mỗi kỳ", "Đạt"],
            ["10", "Mở lại trang Định kỳ", "Không sinh trùng", "Đạt"],
            ["11", "Truy cập dashboard khi chưa đăng nhập", "Chuyển hướng 302 về login", "Đạt"],
            ["12", "Xuất Excel theo khoảng ngày", "File .xlsx đúng dữ liệu và định dạng", "Đạt"],
        ],
        widths=[1.0, 6.2, 6.8, 2.0],
        font_size=9.5,
    )

    heading(doc, "4.4. Đánh giá", 2)
    bullet(doc, "Các chức năng bắt buộc hoạt động đúng, dữ liệu hai tài khoản tách biệt.")
    bullet(doc, "Số liệu dashboard/báo cáo khớp với bảng tổng hợp và dữ liệu seed.")
    bullet(doc, "Import CSV và định kỳ xử lý được dữ liệu thực tế, có cơ chế chống trùng và báo lỗi.")
    bullet(doc, "Độ phủ 93% vượt yêu cầu; các nhánh lỗi chính đều có test.")
    page_break(doc)


def chapter_conclusion(doc):
    heading(doc, "CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", 1)
    heading(doc, "5.1. Kết quả đạt được", 2)
    body(
        doc,
        "Đề tài đã hoàn thành ứng dụng web quản lý chi tiêu cá nhân với đầy đủ chức năng bắt buộc, "
        "giao diện responsive, biểu đồ trực quan và bộ kiểm thử tự động. Ứng dụng dùng MySQL 8, "
        "quản lý schema bằng migration, có dữ liệu demo và tài liệu cài đặt để người khác chạy lại. "
        "Các chức năng nâng cao gồm import CSV, export Excel, giao dịch định kỳ và dark mode đã được "
        "triển khai và kiểm thử.",
    )
    heading(doc, "5.2. Hạn chế", 2)
    bullet(doc, "Chưa có import OFX/PDF sao kê hoặc đồng bộ ngân hàng thật.")
    bullet(doc, "Chưa hỗ trợ nhiều tiền tệ và tỷ giá.")
    bullet(doc, "Chưa có nhắc nhở qua email/thông báo cho giao dịch định kỳ.")
    bullet(doc, "Báo cáo in theo tháng và lưu bộ lọc chưa được triển khai.")
    heading(doc, "5.3. Hướng phát triển", 2)
    bullet(doc, "Bổ sung import OFX/CSV nâng cao, tự động map cột và gợi ý danh mục.")
    bullet(doc, "Thêm giao dịch định kỳ có nhắc nhở, hỗ trợ chu kỳ tuần/quý/năm.")
    bullet(doc, "Bổ sung mục tiêu tiết kiệm, quỹ dự phòng và dự báo chi tiêu bằng thống kê.")
    bullet(doc, "Triển khai CI/CD, PostgreSQL và sao lưu định kỳ khi chạy production.")

    heading(doc, "TÀI LIỆU THAM KHẢO", 1)
    for text in (
        "Flask Documentation — https://flask.palletsprojects.com/",
        "SQLAlchemy 2.0 Documentation — https://docs.sqlalchemy.org/",
        "Flask-SQLAlchemy Documentation — https://flask-sqlalchemy.palletsprojects.com/",
        "Flask-Login Documentation — https://flask-login.readthedocs.io/",
        "Bootstrap 5 Documentation — https://getbootstrap.com/docs/5.3/",
        "Chart.js Documentation — https://www.chartjs.org/docs/latest/",
        "MySQL 8.0 Reference Manual — https://dev.mysql.com/doc/",
        "pytest Documentation — https://docs.pytest.org/",
    ):
        body(doc, text, space_after=3)
    page_break(doc)

    heading(doc, "PHỤ LỤC: HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY", 1)
    heading(doc, "A.1. Cài đặt", 2)
    code(
        doc,
        "cd D:\\Projects\\python-tren-lop\\btl\n"
        "py -3.13 -m venv .venv\n"
        ".\\.venv\\Scripts\\Activate.ps1\n"
        "pip install -r requirements.txt\n"
        "Copy-Item .env.example .env\n"
        "# Sửa SECRET_KEY, MYSQL_* trong .env",
    )
    body(
        doc,
        "Tạo CSDL MySQL bằng một trong hai cách: chạy sql/schema_mysql.sql (đã stamp revision "
        "9c1f4d2b7a10), hoặc tạo database trống rồi chạy flask db upgrade.",
    )
    heading(doc, "A.2. Dữ liệu demo và chạy", 2)
    code(
        doc,
        ".\\.venv\\Scripts\\python.exe -m flask --app run.py db upgrade\n"
        ".\\.venv\\Scripts\\python.exe -m flask --app run.py seed-demo\n"
        ".\\.venv\\Scripts\\python.exe run.py",
    )
    body(doc, "Tài khoản demo: demo / demo12345. Địa chỉ: http://127.0.0.1:5000.")
    heading(doc, "A.3. Kiểm thử", 2)
    code(
        doc,
        ".\\.venv\\Scripts\\python.exe -m pytest\n"
        ".\\.venv\\Scripts\\python.exe -m pytest --cov=app --cov-report=term-missing",
    )


def build():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.2)

    apply_style_font(doc.styles["Normal"], 12)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.25
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)

    title_font = "Times New Roman"
    for style_name in ("Heading 1", "Heading 2", "Heading 3"):
        style = doc.styles[style_name]
        style.font.name = title_font
        style.font.color.rgb = None
        style.font.bold = True

    cover(doc)
    contents(doc)
    chapter_intro(doc)
    chapter_tech(doc)
    chapter_design(doc)
    chapter_impl(doc)
    chapter_tests(doc)
    chapter_conclusion(doc)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(
        fp.add_run("BTL Lập trình Python — Quản lý chi tiêu cá nhân"),
        9,
        italic=True,
    )
    add_page_number(footer.add_paragraph())

    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    path = build()
    print(f"Da tao bao cao: {path}")
