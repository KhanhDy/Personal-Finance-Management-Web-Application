"""Sinh slide thuyết trình 10 trang từ ảnh chụp và kết quả kiểm thử.

Chạy:
    .\\.venv\\Scripts\\python.exe docs\\build_slide.py
Kết quả:
    docs\\Slide_BTL_QuanLyChiTieu.pptx
"""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE_DIR = Path(__file__).resolve().parent
SHOT_DIR = BASE_DIR / "screenshots"
OUTPUT = BASE_DIR / "Slide_BTL_QuanLyChiTieu.pptx"

NAVY = RGBColor(0x0F, 0x17, 0x2A)
BLUE = RGBColor(0x2F, 0x6F, 0xED)
LIGHT = RGBColor(0xF4, 0xF6, 0xF9)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Segoe UI"


def add_text(slide, text, left, top, width, height, size=18, bold=False,
             color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_bullets(slide, items, left, top, width, height, size=18, color=INK):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(10)
        run = paragraph.add_run()
        run.text = "•  " + item
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def add_title_bar(slide, title, number):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    add_text(slide, title, 0.55, 0.2, 11.4, 0.6, size=26, bold=True, color=WHITE)
    add_text(slide, f"{number:02d}", 12.2, 0.28, 0.8, 0.4, size=14, color=RGBColor(0x94, 0xA3, 0xB8),
             align=PP_ALIGN.RIGHT)
    add_text(slide, "BTL Lập trình Python · Quản lý chi tiêu cá nhân", 0.55, 6.95, 8.0, 0.35,
             size=10, color=MUTED)


def add_picture_fit(slide, filename, left, top, max_width, max_height):
    path = SHOT_DIR / filename
    width, height = Image.open(path).size
    scale = min(max_width * 96 / width, max_height * 96 / height)
    final_w = width * scale / 96
    final_h = height * scale / 96
    x = left + (max_width - final_w) / 2
    y = top + (max_height - final_h) / 2
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(final_w), Inches(final_h))


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1 — bìa
    slide = prs.slides.add_slide(blank)
    background = slide.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
    background.fill.solid()
    background.fill.fore_color.rgb = NAVY
    background.line.fill.background()
    add_text(slide, "BÁO CÁO BÀI TẬP LỚN", 0.9, 1.1, 11.5, 0.6, size=20, bold=True,
             color=RGBColor(0x93, 0xA5, 0xC8))
    add_text(slide, "Xây dựng ứng dụng web\nquản lý chi tiêu cá nhân", 0.9, 1.9, 11.5, 2.0,
             size=44, bold=True, color=WHITE)
    add_text(slide, "Python · Flask · MySQL · Bootstrap · Chart.js", 0.9, 4.25, 11.0, 0.5,
             size=20, color=RGBColor(0x93, 0xC5, 0xFD))
    add_text(slide, "Sinh viên thực hiện: ...................................\n"
                    "Giảng viên hướng dẫn: ...................................\n"
                    "Hà Nội, tháng 11 năm 2026",
             0.9, 5.35, 11.0, 1.3, size=15, color=RGBColor(0xCB, 0xD5, 0xE1))

    # 2 — vấn đề & mục tiêu
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Đặt vấn đề và mục tiêu", 2)
    add_bullets(slide, [
        "Ghi chép chi tiêu thủ công dễ sai sót, khó tổng hợp theo tháng.",
        "Cần một ứng dụng web nhỏ gọn, dễ dùng, dữ liệu tách biệt theo tài khoản.",
        "Mục tiêu: quản lý thu/chi, ngân sách, báo cáo trực quan, xuất Excel.",
        "Vận dụng Python, CSDL quan hệ, Flask, kiểm thử tự động.",
        "Hoàn thành 7 chức năng bắt buộc + các chức năng nâng cao.",
    ], 0.75, 1.45, 11.8, 5.0, size=21)

    # 3 — công nghệ
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Công nghệ và kiến trúc", 3)
    add_bullets(slide, [
        "Flask 3 + application factory + Blueprint theo module.",
        "SQLAlchemy 2, Flask-SQLAlchemy, Flask-Migrate (Alembic).",
        "MySQL 8 (InnoDB, utf8mb4); PyMySQL; SQLite in-memory cho test.",
        "Flask-Login + Werkzeug hash; Flask-WTF validate và CSRF.",
        "Jinja2 + Bootstrap 5 + Chart.js 4; pytest + pytest-cov.",
        "Tiền dùng Numeric(14,2) + Decimal; mọi query lọc user_id.",
    ], 0.75, 1.45, 11.8, 5.0, size=20)

    # 4 — chức năng
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Chức năng chính", 4)
    add_bullets(slide, [
        "Tài khoản: đăng ký, đăng nhập, đăng xuất, đổi mật khẩu.",
        "Danh mục: CRUD thu/chi, 11 danh mục mặc định, chặn xoá khi còn dữ liệu.",
        "Giao dịch: CRUD, lọc ngày/danh mục/loại/từ khoá, phân trang.",
        "Tổng quan: thu, chi, số dư, top danh mục, giao dịch gần nhất.",
        "Báo cáo: biểu đồ tròn/cột/đường, bảng tổng hợp, export Excel.",
        "Ngân sách: hạn mức tháng, cảnh báo 80% và 100%.",
        "Nâng cao: import CSV, giao dịch định kỳ, dark mode.",
    ], 0.75, 1.35, 11.8, 5.4, size=19)

    # 5 — dashboard
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Dashboard tổng quan", 5)
    add_picture_fit(slide, "01-dashboard.png", 0.55, 1.2, 8.5, 5.5)
    add_bullets(slide, [
        "KPI tháng hiện tại",
        "Top 5 danh mục chi",
        "5 giao dịch gần nhất",
        "Số liệu tính bằng SQL aggregate",
    ], 9.25, 1.7, 3.7, 4.5, size=16)

    # 6 — giao dịch
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Quản lý giao dịch", 6)
    add_picture_fit(slide, "02-transactions.png", 0.55, 1.2, 8.5, 5.5)
    add_bullets(slide, [
        "Lọc theo khoảng ngày",
        "Lọc danh mục, loại",
        "Tìm theo ghi chú",
        "Phân trang 20 dòng",
        "Thêm/sửa/xoá an toàn",
    ], 9.25, 1.55, 3.7, 4.8, size=16)

    # 7 — báo cáo & ngân sách
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Báo cáo và ngân sách", 7)
    add_picture_fit(slide, "06-reports.png", 0.45, 1.15, 7.2, 5.55)
    add_picture_fit(slide, "04-budgets.png", 7.75, 1.15, 5.1, 5.55)

    # 8 — nâng cao
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Chức năng nâng cao", 8)
    add_picture_fit(slide, "03-import.png", 0.45, 1.2, 4.1, 5.2)
    add_picture_fit(slide, "05-recurring.png", 4.7, 1.2, 4.1, 5.2)
    add_picture_fit(slide, "07-dark-mode.png", 8.95, 1.2, 3.9, 5.2)
    add_text(slide, "Import CSV · Giao dịch định kỳ · Dark mode", 0.5, 6.55, 12.2, 0.35,
             size=14, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

    # 9 — kiểm thử
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Kiểm thử và kết quả", 9)
    add_text(slide, "109", 0.9, 1.5, 3.6, 1.4, size=72, bold=True, color=BLUE,
             align=PP_ALIGN.CENTER)
    add_text(slide, "test tự động", 0.9, 2.9, 3.6, 0.4, size=20, color=MUTED,
             align=PP_ALIGN.CENTER)
    add_text(slide, "93%", 4.9, 1.5, 3.6, 1.4, size=72, bold=True, color=RGBColor(0x1E, 0x7A, 0x45),
             align=PP_ALIGN.CENTER)
    add_text(slide, "coverage (mục tiêu 60%)", 4.9, 2.9, 3.6, 0.4, size=18, color=MUTED,
             align=PP_ALIGN.CENTER)
    add_text(slide, "12", 8.9, 1.5, 3.6, 1.4, size=72, bold=True, color=RGBColor(0x9C, 0x36, 0xB5),
             align=PP_ALIGN.CENTER)
    add_text(slide, "kịch bản kiểm thử tay", 8.9, 2.9, 3.6, 0.4, size=18, color=MUTED,
             align=PP_ALIGN.CENTER)
    add_bullets(slide, [
        "Test auth, CRUD, lọc, IDOR, ngân sách, API JSON.",
        "Test import CSV: định dạng tiền/ngày, dòng lỗi, cách ly dữ liệu.",
        "Test định kỳ: sinh đúng kỳ, chống trùng, tắt mẫu, CLI.",
        "pytest chạy trên SQLite in-memory, không cần MySQL.",
    ], 0.9, 3.7, 11.6, 2.8, size=17)

    # 10 — kết luận
    slide = prs.slides.add_slide(blank)
    add_title_bar(slide, "Kết luận và hướng phát triển", 10)
    add_bullets(slide, [
        "Hoàn thành đầy đủ 7 chức năng bắt buộc và 4 chức năng nâng cao.",
        "Dữ liệu tách biệt theo người dùng, có test chống IDOR.",
        "Giao diện responsive, báo cáo trực quan, có dark mode.",
        "Có dữ liệu demo, README và báo cáo để chạy lại từ đầu.",
        "Hướng phát triển: import OFX, nhắc nhở định kỳ, mục tiêu tiết kiệm,",
        "dự báo chi tiêu và triển khai CI/CD.",
    ], 0.75, 1.35, 11.8, 4.0, size=20)
    add_text(slide, "Xin cảm ơn thầy cô và các bạn đã lắng nghe!", 0.75, 5.65, 11.8, 0.6,
             size=24, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

    prs.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    path = build()
    print(f"Da tao slide: {path}")
