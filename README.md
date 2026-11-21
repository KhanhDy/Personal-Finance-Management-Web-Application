# Ứng dụng web quản lý chi tiêu cá nhân (BTL Lập trình Python)

Ứng dụng Flask giúp mỗi người dùng ghi lại thu/chi, đặt ngân sách theo tháng và xem báo cáo trực quan. Dữ liệu của từng tài khoản được tách biệt hoàn toàn.

## Chức năng

**Bắt buộc**

- Đăng ký, đăng nhập, đăng xuất, đổi mật khẩu; mỗi tài khoản chỉ thấy dữ liệu của mình.
- Danh mục thu/chi: CRUD, bộ 11 danh mục mặc định khi đăng ký, chặn xoá khi còn dữ liệu liên quan.
- Giao dịch: thêm/sửa/xoá, lọc theo khoảng ngày – danh mục – loại – từ khoá, phân trang 20 dòng.
- Tổng quan: tổng thu, tổng chi, số dư tháng hiện tại, top 5 danh mục chi, 5 giao dịch gần nhất.
- Báo cáo: biểu đồ tròn theo danh mục, cột theo tháng, đường theo ngày; bảng tổng hợp; xuất Excel.
- Ngân sách: hạn mức theo danh mục hoặc tổng, theo tháng; cảnh báo vàng ≥ 80%, đỏ ≥ 100%.
- Phân quyền dữ liệu: mọi truy vấn đều lọc `user_id`; sửa URL của người khác trả 404.

**Nâng cao**

- Nhập giao dịch từ CSV (nhận cột tiếng Việt/Anh, báo lỗi theo từng dòng, tệp mẫu tải sẵn).
- Giao dịch định kỳ hằng tháng (tiền nhà, internet, lương…), tự sinh khi đến hạn, chống sinh trùng.
- Xuất báo cáo Excel, dark mode có lưu lựa chọn.

## Công nghệ

Python 3.13 · Flask 3 · SQLAlchemy 2 + Flask-SQLAlchemy · Flask-Migrate (Alembic) · Flask-Login · Flask-WTF · MySQL 8 (PyMySQL) · Jinja2 + Bootstrap 5 · Chart.js 4 · pytest.

## Cài đặt

```powershell
cd D:\Projects\python-tren-lop\btl

# 1. Môi trường ảo
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Cấu hình
Copy-Item .env.example .env
# Sửa SECRET_KEY và MYSQL_* trong .env
```

### Tạo CSDL MySQL

Chọn **một** trong hai cách:

```powershell
# Cách A: tạo schema sẵn (đã gồm bảng + stamp Alembic)
Get-Content .\sql\schema_mysql.sql -Raw | mysql -u root -p
```

```powershell
# Cách B: để Flask-Migrate quản lý schema
# Chỉ tạo database trống trước:
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS personal_finance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
```

> Không chạy `flask db upgrade` sau cách A vì file SQL đã ghi revision `9c1f4d2b7a10`.
> Với CSDL đang ở revision cũ `6a186b278893`, chạy `flask db upgrade` để thêm bảng `recurring_transactions`.

### Dữ liệu demo và chạy ứng dụng

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo
.\.venv\Scripts\python.exe run.py
```

Mở http://127.0.0.1:5000.

`python run.py` đọc `FLASK_DEBUG` từ `.env` (đặt `1` khi phát triển, `0` khi chạy production); không còn bật debug cứng trong code.

| Tài khoản | Mật khẩu |
|---|---|
| `demo` | `demo12345` |

`seed-demo` tạo ~213 giao dịch trong 3 tháng, ngân sách tháng hiện tại và 2 mẫu định kỳ. Dùng `--reset` để tạo lại từ đầu:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo --reset
```

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
```

Bộ test hiện có **109 test**, độ phủ **93%** (yêu cầu ≥ 60%). Test dùng SQLite in-memory nên không cần MySQL.

## Báo cáo và slide

- `docs/BaoCao_BTL_QuanLyChiTieu.docx` — báo cáo đầy đủ (5 chương, bảng thiết kế, 8 ảnh chụp màn hình, bảng kiểm thử).
- `docs/Slide_BTL_QuanLyChiTieu.pptx` — slide thuyết trình 10 trang.
- `docs/screenshots/` — ảnh chụp ứng dụng với dữ liệu demo.

Sinh lại tài liệu sau khi đổi code/giao diện:

```powershell
.\.venv\Scripts\python.exe docs\build_bao_cao.py
.\.venv\Scripts\python.exe docs\build_slide.py
```

## Các lệnh thường dùng

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
.\.venv\Scripts\python.exe -m flask --app run.py db check
.\.venv\Scripts\python.exe -m flask --app run.py run-recurring
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo
.\.venv\Scripts\python.exe -m pytest
```

## Cấu trúc chính

```text
btl/
├─ run.py / wsgi.py          # entry point dev / production
├─ Procfile                  # gunicorn cho Render, Railway...
├─ app/
│  ├─ __init__.py            # create_app(), đăng ký blueprint + CLI
│  ├─ config.py              # Config / TestConfig
│  ├─ models.py              # User, Category, Transaction, Budget, RecurringTransaction
│  ├─ defaults.py            # 11 danh mục mặc định
│  ├─ stats.py               # truy vấn thống kê dùng chung
│  ├─ recurring_core.py      # sinh giao dịch định kỳ
│  ├─ cli.py                 # seed-demo, run-recurring
│  ├─ auth/ main/ categories/ transactions/ budgets/ recurring/ reports/ api/
│  ├─ transactions/importer.py  # parser CSV
│  ├─ templates/             # Jinja2 + Bootstrap 5
│  └─ static/css/app.css     # giao diện + dark mode
├─ migrations/               # Alembic (2 revision)
├─ sql/schema_mysql.sql      # schema MySQL 8 đầy đủ
├─ tests/                    # 109 test pytest
└─ docs/                     # wireframe + tài liệu thiết kế
```

## Route chính

| Method | URL | Chức năng |
|---|---|---|
| GET/POST | `/auth/register`, `/auth/login` | Đăng ký / đăng nhập |
| GET | `/` | Tổng quan |
| GET | `/transactions` | Danh sách + lọc + phân trang |
| GET/POST | `/transactions/new`, `/transactions/<id>/edit` | Thêm / sửa giao dịch |
| GET/POST | `/transactions/import` | Nhập CSV |
| GET | `/transactions/import/template.csv` | Tệp CSV mẫu |
| GET/POST | `/categories`, `/budgets`, `/recurring` | CRUD danh mục / ngân sách / định kỳ |
| POST | `/recurring/run` | Sinh giao dịch định kỳ đến hạn |
| GET | `/reports?from=&to=` | Báo cáo + biểu đồ |
| GET | `/reports/export.xlsx` | Xuất Excel |
| GET | `/api/stats/by-category`, `/api/stats/monthly`, `/api/stats/daily` | JSON cho Chart.js |

## Định dạng CSV nhập giao dịch

Dòng đầu là tiêu đề, chấp nhận tên cột tiếng Việt hoặc tiếng Anh:

```csv
Ngày,Loại,Danh mục,Số tiền,Ghi chú,Phương thức
2026-11-01,expense,Ăn uống,50000,Ăn trưa,cash
2026-11-02,expense,Di chuyển,"1.250.000",Xăng xe,bank
2026-11-05,income,Lương,15000000,Lương tháng 11,bank
```

- Ngày: `YYYY-MM-DD` hoặc `DD/MM/YYYY`.
- Loại: `thu/chi` hoặc `income/expense`.
- Số tiền: `50.000`, `50000`, `1,250,000` đều được; không dùng `float`.
- Danh mục phải tồn tại đúng loại thu/chi; dòng lỗi được báo theo số dòng, các dòng hợp lệ vẫn được nhập.

## Triển khai (Render / Railway)

`render.yaml` có sẵn cho Render Blueprint: dịch vụ web tự build bằng `requirements.txt`, chạy gunicorn qua `wsgi.py`, pin Python 3.13.12 và tự sinh `SECRET_KEY`; bạn chỉ cần khai báo `DATABASE_URL`. URI dạng `mysql://...` được đổi sang driver `mysql+pymysql://` ở `app/config.py`.

1. Đưa code lên GitHub (không commit `.env`, `.venv`, file DB).
2. Tạo MySQL managed database, lấy connection URI.
3. Tạo Web Service từ `render.yaml` (hoặc tự khai báo build command `pip install -r requirements.txt` và start command trong `render.yaml`/`Procfile`).
4. Đặt biến môi trường: `SECRET_KEY`, `DATABASE_URL` (hoặc `MYSQL_*`), `FLASK_DEBUG=0`.
5. Chạy một lần trên server (Render Shell): `flask --app run.py db upgrade` rồi `flask --app run.py seed-demo` (hoặc tạo tài khoản riêng). Gói free không hỗ trợ pre-deploy command nên bước migrate này làm thủ công.
6. Kiểm tra `https://<domain>/auth/login`, đăng nhập tài khoản demo.

> MySQL 8 mặc định dùng `caching_sha2_password`; `requirements.txt` đã có `cryptography` để PyMySQL xác thực được. Nếu dùng MySQL cũ hơn hoặc tài khoản `mysql_native_password` thì không cần thay đổi gì.

## Lưu ý kỹ thuật

- Tiền dùng `Numeric(14,2)` + `Decimal`; tổng tính bằng SQL `func.sum`.
- MySQL 8 trả `OperationalError 3819` khi vi phạm CHECK (không phải `IntegrityError`), nên số tiền luôn được validate ở form trước khi ghi.
- Xoá danh mục bị chặn nếu còn giao dịch hoặc mẫu định kỳ; muốn xoá phải xử lý dữ liệu liên quan trước.
- Ngày giao dịch là kiểu `Date`, kỳ báo cáo tính theo tháng dương lịch; lọc ngày dùng `>= from` và `<= to`.
- `SECRET_KEY` trong `.env` chỉ dùng khi phát triển; production phải đặt biến môi trường thật.
