"""Sinh file Word cho Giai đoạn 1: ERD + wireframe + route map.

Chạy:  .\\.venv\\Scripts\\python.exe docs\\build_docs.py
Kết quả: docs\\GiaiDoan1_ThietKe.docx
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent
WIREFRAME_DIR = BASE_DIR / "wireframes"
OUTPUT = BASE_DIR / "GiaiDoan1_ThietKe.docx"

FONT = "Times New Roman"


# ---------------------------------------------------------------- helpers


def set_run_font(run, size=12, bold=False, italic=False, color=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color or RGBColor(0, 0, 0)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:eastAsia"), FONT)


def apply_style_font(style, size, bold=False, italic=False):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def shade_cell(cell, fill="DCE6F1"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(table, top=60, bottom=60, left=90, right=90):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for name, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{name}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tbl_pr.append(mar)


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    tr_pr.append(cant)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Trang ")
    set_run_font(run, 10)
    run = paragraph.add_run()
    set_run_font(run, 10)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)


def body(doc, text, bold_prefix=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.25
    if bold_prefix:
        set_run_font(p.add_run(bold_prefix), 12, bold=True)
    set_run_font(p.add_run(text), 12)
    return p


def bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.2
    if bold_prefix:
        set_run_font(p.add_run(bold_prefix), 12, bold=True)
    set_run_font(p.add_run(text), 12)
    return p


def heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    for run in p.runs:
        set_run_font(run, 15 if level == 1 else 13, bold=True)
    return p


def make_table(doc, headings, rows, widths, font_size=10.5):
    table = doc.add_table(rows=1, cols=len(headings))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_cell_margins(table)

    header = table.rows[0]
    repeat_header(header)
    no_split(header)
    for idx, text in enumerate(headings):
        cell = header.cells[idx]
        cell.width = Cm(widths[idx])
        shade_cell(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        set_run_font(p.add_run(text), font_size, bold=True)

    for row_data in rows:
        row = table.add_row()
        no_split(row)
        for idx, text in enumerate(row_data):
            cell = row.cells[idx]
            cell.width = Cm(widths[idx])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            if idx == 0 and len(text) <= 3:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_run_font(p.add_run(text), font_size)
    return table


# ---------------------------------------------------------------- document


def build():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)

    normal = doc.styles["Normal"]
    apply_style_font(normal, 12)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(6)

    for name, size in (("Heading 1", 15), ("Heading 2", 13)):
        try:
            apply_style_font(doc.styles[name], size, bold=True)
        except KeyError:
            pass

    # -------- trang bìa rút gọn
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(40)
    set_run_font(p.add_run("BÀI TẬP LỚN MÔN LẬP TRÌNH PYTHON"), 16, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("GIAI ĐOẠN 1 — PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG"), 14, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    set_run_font(p.add_run("Đề tài: Xây dựng ứng dụng web quản lý chi tiêu cá nhân"), 14, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    set_run_font(p.add_run("Thư mục dự án: D:\\Projects\\python-tren-lop\\btl"), 12, italic=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("Công nghệ: Flask 3 · SQLAlchemy 2 · MySQL 8 · Bootstrap 5 · Chart.js"), 12, italic=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    set_run_font(p.add_run("Hà Nội, tháng 11 năm 2026"), 12)

    doc.add_page_break()

    # -------- 1. ERD
    heading(doc, "1. Mô hình dữ liệu (ERD)", 1)
    body(
        doc,
        "Hệ thống gồm bốn thực thể: users, categories, transactions và budgets. "
        "Mọi thực thể nghiệp vụ đều gắn với user_id để bảo đảm mỗi người dùng chỉ "
        "truy cập dữ liệu của chính mình. Số tiền dùng kiểu NUMERIC(14,2) và được "
        "xử lý bằng Decimal ở tầng Python, không dùng float.",
    )

    heading(doc, "1.1. Danh sách thực thể", 2)
    make_table(
        doc,
        ["Thực thể", "Ý nghĩa", "Khóa chính", "Cột quan trọng", "Ràng buộc chính"],
        [
            ["users", "Tài khoản người dùng", "id", "username, email, password_hash, currency",
             "UNIQUE(username), UNIQUE(email); mật khẩu lưu dạng hash"],
            ["categories", "Danh mục thu/chi; user_id = NULL là danh mục mặc định dùng chung", "id",
             "user_id, name, type, icon, color",
             "UNIQUE(user_id, name, type); CHECK type IN ('income','expense')"],
            ["transactions", "Giao dịch thu hoặc chi", "id",
             "user_id, category_id, type, amount, occurred_at, payment_method, note",
             "CHECK amount > 0; FK user/category; INDEX(user_id, occurred_at)"],
            ["budgets", "Hạn mức chi tiêu theo danh mục và tháng", "id",
             "user_id, category_id, period (YYYY-MM), amount_limit",
             "UNIQUE(user_id, category_id, period); CHECK amount_limit > 0"],
        ],
        widths=[2.2, 3.4, 1.5, 4.4, 4.5],
    )

    heading(doc, "1.2. Quan hệ giữa các thực thể", 2)
    bullet(doc, "users (1) — (N) categories qua categories.user_id, ON DELETE CASCADE. "
                "user_id cho phép NULL để biểu diễn danh mục mặc định.")
    bullet(doc, "users (1) — (N) transactions và users (1) — (N) budgets qua user_id, "
                "ON DELETE CASCADE.")
    bullet(doc, "categories (1) — (N) transactions qua category_id, ON DELETE RESTRICT: "
                "chặn xoá danh mục khi vẫn còn giao dịch tham chiếu.")
    bullet(doc, "categories (1) — (N) budgets qua category_id, ON DELETE CASCADE; "
                "category_id = NULL nghĩa là ngân sách tổng của tháng.")

    heading(doc, "1.3. Quy ước triển khai", 2)
    bullet(doc, "Tiền tệ: Numeric(14,2) + Decimal; tổng hợp bằng SQL func.sum, không cộng vòng lặp.")
    bullet(doc, "Ngày phát sinh: kiểu Date; lọc kỳ bằng điều kiện nửa mở [from, to + 1 ngày).")
    bullet(doc, "Kỳ ngân sách: chuỗi 'YYYY-MM' (VARCHAR(7)); mỗi user chỉ có một ngân sách "
                "cho mỗi danh mục trong một tháng.")
    bullet(doc, "MySQL 8 (utf8mb4, InnoDB) là CSDL chạy chính, kết nối qua PyMySQL; "
                "test tự động dùng SQLite in-memory. SQLite vẫn bật PRAGMA foreign_keys = ON.")
    bullet(doc, "Quản lý schema bằng Flask-Migrate; revision khởi tạo: 6a186b278893. "
                "Schema tham chiếu cho MySQL: sql/schema_mysql.sql (đã kiểm tra khớp model "
                "bằng flask db check).")

    # -------- 2. Wireframe
    heading(doc, "2. Wireframe 6 màn hình chính", 1)
    body(
        doc,
        "Sáu màn hình dưới đây được thiết kế theo hướng tối giản, ưu tiên luồng thao tác "
        "chính. Mỗi wireframe kèm ghi chú kỹ thuật về validate, phân quyền và dữ liệu cần "
        "chuẩn bị cho Backend. Bản HTML đầy đủ nằm tại docs/wireframes/wireframes.html.",
    )

    screens = [
        ("2.1. Đăng nhập", "wf-01-login.png", "Hình 1. Wireframe màn hình Đăng nhập",
         "Form đăng nhập trung tâm, hiển thị lỗi ngay dưới ô mật khẩu và liên kết sang trang đăng ký."),
        ("2.2. Dashboard", "wf-02-dashboard.png", "Hình 2. Wireframe màn hình Dashboard",
         "Bốn thẻ KPI theo tháng, cảnh báo ngân sách, biểu đồ thu/chi 6 tháng, cơ cấu chi tiêu "
         "và bảng giao dịch gần nhất."),
        ("2.3. Danh sách giao dịch", "wf-03-transactions.png", "Hình 3. Wireframe màn hình Danh sách giao dịch",
         "Bộ lọc theo khoảng ngày, danh mục, loại và từ khoá; bảng dữ liệu có phân trang và thao tác sửa/xoá."),
        ("2.4. Form giao dịch", "wf-04-transaction-form.png", "Hình 4. Wireframe màn hình Form giao dịch",
         "Dùng chung cho thêm và sửa; chọn loại thu/chi, số tiền, danh mục, ngày, phương thức và ghi chú."),
        ("2.5. Ngân sách", "wf-05-budgets.png", "Hình 5. Wireframe màn hình Ngân sách",
         "Tổng hợp hạn mức theo tháng và tiến độ từng danh mục, cảnh báo vàng khi đạt 80% và đỏ khi đạt 100%."),
        ("2.6. Báo cáo", "wf-06-reports.png", "Hình 6. Wireframe màn hình Báo cáo",
         "Chọn khoảng thời gian, xem biểu đồ theo tháng/danh mục/ngày, bảng tổng hợp và xuất Excel."),
    ]

    for title, filename, caption, description in screens:
        heading(doc, title, 2)
        body(doc, description, space_after=4)
        image_path = WIREFRAME_DIR / filename
        if not image_path.exists():
            raise FileNotFoundError(f"Thiếu ảnh wireframe: {image_path}")
        pic_paragraph = doc.add_paragraph()
        pic_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic_paragraph.paragraph_format.space_after = Pt(2)
        pic_paragraph.add_run().add_picture(str(image_path), width=Cm(16))

        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(10)
        set_run_font(cap.add_run(caption), 11, italic=True)

    # -------- 3. Route map
    heading(doc, "3. Route map (checklist triển khai)", 1)
    body(
        doc,
        "Bảng dưới đây là danh sách route chính thức dùng làm checklist khi lập trình. "
        "Cột Ghi chú nêu quyền truy cập và yêu cầu kỹ thuật đi kèm. Mọi route nghiệp vụ "
        "đều yêu cầu đăng nhập và luôn lọc dữ liệu theo current_user.id.",
    )

    routes = [
        ["1", "GET, POST", "/auth/register", "Đăng ký tài khoản", "Guest · validate trùng username/email, mật khẩu ≥ 8 ký tự"],
        ["2", "GET, POST", "/auth/login", "Đăng nhập", "Guest · redirect next an toàn, thông báo lỗi chung"],
        ["3", "POST", "/auth/logout", "Đăng xuất", "User · CSRF, xoá session"],
        ["4", "GET, POST", "/auth/password", "Đổi mật khẩu", "User · kiểm tra mật khẩu cũ (tuỳ chọn)"],
        ["5", "GET", "/", "Dashboard tháng hiện tại", "User · 4 KPI + top danh mục + 5 giao dịch gần nhất"],
        ["6", "GET", "/transactions", "Danh sách, lọc, phân trang", "User · query: from, to, category, type, q, page"],
        ["7", "GET, POST", "/transactions/new", "Thêm giao dịch", "User · category phải thuộc user hoặc mặc định"],
        ["8", "GET, POST", "/transactions/<id>/edit", "Sửa giao dịch", "User + owner · sai chủ sở hữu trả 404"],
        ["9", "POST", "/transactions/<id>/delete", "Xoá giao dịch", "User + owner · POST + CSRF, PRG"],
        ["10", "GET", "/categories", "Danh sách danh mục", "User · kèm danh mục mặc định"],
        ["11", "GET, POST", "/categories/new", "Thêm danh mục", "User · chặn trùng tên trong cùng loại"],
        ["12", "GET, POST", "/categories/<id>/edit", "Sửa danh mục", "User + owner"],
        ["13", "POST", "/categories/<id>/delete", "Xoá danh mục", "User + owner · chặn nếu còn giao dịch"],
        ["14", "GET", "/budgets", "Ngân sách theo tháng", "User · query period=YYYY-MM, thống kê đã chi"],
        ["15", "GET, POST", "/budgets/new", "Đặt ngân sách", "User · UNIQUE(user, category, period)"],
        ["16", "GET, POST", "/budgets/<id>/edit", "Sửa ngân sách", "User + owner · amount_limit > 0"],
        ["17", "POST", "/budgets/<id>/delete", "Xoá ngân sách", "User + owner · POST + CSRF"],
        ["18", "GET", "/reports", "Báo cáo thu chi", "User · query from, to, group_by"],
        ["19", "GET", "/reports/export.xlsx", "Xuất báo cáo Excel", "User · openpyxl, đúng bộ lọc hiện tại"],
        ["20", "GET", "/api/stats/by-category", "JSON cơ cấu theo danh mục", "User · {labels, values, colors}"],
        ["21", "GET", "/api/stats/monthly", "JSON thu/chi theo tháng", "User · query year, 12 điểm dữ liệu"],
    ]
    make_table(
        doc,
        ["STT", "Method", "URL", "Chức năng", "Ghi chú / quyền"],
        routes,
        widths=[1.1, 2.3, 4.4, 3.7, 4.5],
        font_size=10,
    )

    # -------- 4. Kết quả
    heading(doc, "4. Kết quả hoàn thành giai đoạn 1", 1)
    bullet(doc, "app/models.py: 4 mô hình User, Category, Transaction, Budget kèm quan hệ, "
                "ràng buộc CHECK/UNIQUE và index.")
    bullet(doc, "Flask-Migrate: đã tạo migrations/ và áp dụng revision 6a186b278893.")
    bullet(doc, "MySQL: sql/schema_mysql.sql tạo database personal_finance + 4 bảng + bảng "
                "alembic_version, khớp thiết kế ERD và model (flask db check sạch).")
    bullet(doc, "docs/wireframes/: 6 ảnh PNG và file HTML nguồn của wireframe.")
    bullet(doc, "Tài liệu này: ERD, wireframe và route map dùng làm checklist cho giai đoạn 3–4.")

    # -------- footer
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(fp.add_run("BTL Lập trình Python — Quản lý chi tiêu cá nhân | Giai đoạn 1"), 9, italic=True)
    add_page_number(footer.add_paragraph())

    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    path = build()
    print(f"Da tao: {path}")
