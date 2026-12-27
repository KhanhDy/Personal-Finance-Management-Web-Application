# Ứng dụng web quản lý chi tiêu cá nhân (BTL Lập trình Python)

Ứng dụng Flask giúp mỗi người dùng ghi lại thu/chi, đặt ngân sách theo tháng và xem báo cáo trực quan. Dữ liệu của từng tài khoản được tách biệt hoàn toàn (mọi truy vấn đều lọc theo `user_id`).

## 1. Chức năng

**Bắt buộc**

- Đăng ký, đăng nhập, đăng xuất, đổi mật khẩu; mỗi tài khoản chỉ thấy dữ liệu của mình.
- Danh mục thu/chi: CRUD, bộ 11 danh mục mặc định khi đăng ký, chặn xoá khi còn dữ liệu liên quan.
- Giao dịch: thêm/sửa/xoá, lọc theo khoảng ngày – danh mục – loại – từ khoá, phân trang 20 dòng.
- Tổng quan: tổng thu, tổng chi, số dư tháng hiện tại, top 5 danh mục chi, 5 giao dịch gần nhất.
- Báo cáo: biểu đồ tròn theo danh mục, cột theo tháng, đường theo ngày; bảng tổng hợp; xuất Excel.
- Ngân sách: hạn mức theo danh mục hoặc tổng, theo tháng; cảnh báo vàng ≥ 80%, đỏ ≥ 100%.
- Phân quyền dữ liệu: sửa URL của người khác trả 404, không lộ dữ liệu.

**Nâng cao**

- Nhập giao dịch từ CSV (nhận cột tiếng Việt/Anh, báo lỗi theo từng dòng, tệp mẫu tải sẵn).
- Giao dịch định kỳ hằng tháng (tiền nhà, internet, lương…), tự sinh khi đến hạn, chống sinh trùng.
- Xuất báo cáo Excel, dark mode có lưu lựa chọn, định dạng tiền `1.250.000 ₫`.

## 2. Yêu cầu

| Thành phần | Phiên bản / ghi chú |
|---|---|
| Hệ điều hành | Windows (lệnh trong README dùng PowerShell), Linux/macOS vẫn chạy được |
| Python | 3.13 (đã thử với 3.13.12; 3.11+ cũng tương thích) |
| Cơ sở dữ liệu | MySQL 8 (`utf8mb4`) làm CSDL chính; SQLite in-memory chỉ dùng cho pytest |
| Công cụ | `pip`, `git`; tài khoản MySQL có quyền `CREATE DATABASE` (nếu chưa tạo schema) |
| Trình duyệt | Chrome/Edge/Firefox hiện đại (Chart.js 4 + Bootstrap 5 tải từ CDN) |

Công nghệ: Python 3.13 · Flask 3 · SQLAlchemy 2 + Flask-SQLAlchemy · Flask-Migrate (Alembic) · Flask-Login · Flask-WTF · PyMySQL · Jinja2 + Bootstrap 5 · Chart.js 4 · openpyxl · pytest. Danh sách đầy đủ nằm trong `requirements.txt`.

## 3. Cài đặt

```powershell
cd D:\Projects\python-tren-lop\btl

# 1. Tạo và kích hoạt môi trường ảo
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Cài thư viện
pip install -r requirements.txt

# 3. Tạo file cấu hình
Copy-Item .env.example .env
# Mở .env, đổi SECRET_KEY và khai báo MYSQL_* cho đúng máy của bạn
```

Nếu PowerShell chặn `Activate.ps1`, chạy `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` rồi thử lại.

Tạo `SECRET_KEY` ngẫu nhiên:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

## 4. Biến môi trường (file `.env`)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `SECRET_KEY` | Sinh ngẫu nhiên khi `FLASK_DEBUG=1` | Khoá ký session/CSRF. **Bắt buộc phải đặt khi deploy**, nếu không app sẽ lỗi khởi động. |
| `MYSQL_HOST` | `127.0.0.1` | Địa chỉ máy chủ MySQL. |
| `MYSQL_PORT` | `3306` | Cổng MySQL. |
| `MYSQL_USER` | `root` | Tên đăng nhập MySQL. |
| `MYSQL_PASSWORD` | rỗng | Mật khẩu MySQL. |
| `MYSQL_DB` | `personal_finance` | Tên CSDL. |
| `DATABASE_URL` | không | Nếu đặt sẽ **ưu tiên** hơn `MYSQL_*`. URI `mysql://...` tự được đổi sang driver `mysql+pymysql://`. |
| `FLASK_APP` | `run.py` | Entry point cho lệnh `flask`. |
| `FLASK_DEBUG` | `1` | `1/true/yes` bật debug khi chạy `python run.py`; deploy phải đặt `0`. |

Ví dụ `.env` dùng CSDL tại máy:

```dotenv
SECRET_KEY=danh-chuoi-ngau-nhien-vao-day
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=matkhau-cua-ban
MYSQL_DB=personal_finance
FLASK_APP=run.py
FLASK_DEBUG=1
```

> `.env` đã nằm trong `.gitignore`. Không commit `SECRET_KEY`, mật khẩu hay file CSDL.

## 5. Tạo CSDL, migrate và seed dữ liệu

Chọn **một** trong hai cách tạo schema:

```powershell
# Cách A: chạy script schema có sẵn (đã gồm bảng + stamp revision 9c1f4d2b7a10)
Get-Content .\sql\schema_mysql.sql -Raw | mysql -u root -p
```

```powershell
# Cách B: để Flask-Migrate quản lý — chỉ cần tạo CSDL trống trước
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS personal_finance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
```

Không chạy `db upgrade` sau cách A vì file SQL đã ghi revision mới nhất. Nếu CSDL đang ở revision cũ `6a186b278893`, chạy `db upgrade` để thêm bảng `recurring_transactions`.

Tạo dữ liệu demo (khoảng 213 giao dịch trong 3 tháng, ngân sách tháng hiện tại, 2 mẫu định kỳ) rồi chạy app:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo
.\.venv\Scripts\python.exe run.py
```

Mở <http://127.0.0.1:5000>. Để tạo lại dữ liệu demo từ đầu:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo --reset
```

### Tài khoản demo

| Tên đăng nhập | Mật khẩu |
|---|---|
| `demo` | `demo12345` |

Có thể đổi tên/mật khẩu khi seed: `flask --app run.py seed-demo --username <ten> --password <mat-khau>`.

Các lệnh hữu ích khác:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db check          # kiểm tra revision
.\.venv\Scripts\python.exe -m flask --app run.py run-recurring     # sinh giao dịch định kỳ đến hạn
```

## 6. Ảnh chụp màn hình

Ảnh được chụp với dữ liệu demo, nằm trong `docs/screenshots/`.

| Tổng quan | Danh sách giao dịch |
|---|---|
| ![Tổng quan](docs/screenshots/01-dashboard.png) | ![Danh sách giao dịch](docs/screenshots/02-transactions.png) |

| Nhập CSV | Ngân sách |
|---|---|
| ![Nhập CSV](docs/screenshots/03-import.png) | ![Ngân sách](docs/screenshots/04-budgets.png) |

| Giao dịch định kỳ | Báo cáo và biểu đồ |
|---|---|
| ![Giao dịch định kỳ](docs/screenshots/05-recurring.png) | ![Báo cáo](docs/screenshots/06-reports.png) |

| Dark mode | Form giao dịch |
|---|---|
| ![Dark mode](docs/screenshots/07-dark-mode.png) | ![Form giao dịch](docs/screenshots/08-transaction-form.png) |

Báo cáo Word và slide thuyết trình dùng chính các ảnh này:

- `docs/BaoCao_BTL_QuanLyChiTieu.docx` — báo cáo 5 chương (thiết kế, triển khai, kiểm thử…).
- `docs/Slide_BTL_QuanLyChiTieu.pptx` — slide 10 trang.
- Sinh lại khi đổi nội dung: `python docs\build_bao_cao.py`, `python docs\build_slide.py`.

## 7. Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
```

Bộ test hiện có **109 test**, độ phủ **93%** (yêu cầu ≥ 60%). Test dùng SQLite in-memory (`TestConfig`) nên không cần MySQL. Các test kiểm tra cả IDOR (sửa/xoá dữ liệu của user khác), ngân sách, import CSV, định kỳ và CLI.

## 8. Cấu trúc chính

```text
btl/
├─ run.py / wsgi.py          # entry point dev / production
├─ Procfile, render.yaml     # cấu hình deploy
├─ .env.example              # mẫu biến môi trường
├─ app/
│  ├─ __init__.py            # create_app(), đăng ký blueprint + CLI
│  ├─ config.py              # Config / TestConfig
│  ├─ models.py              # User, Category, Transaction, Budget, RecurringTransaction
│  ├─ utils.py               # vnd(), parse_date(), parse_period()...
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
└─ docs/                     # wireframe, ảnh chụp, báo cáo, slide
```

## 9. Route chính

| Method | URL | Chức năng |
|---|---|---|
| GET/POST | `/auth/register`, `/auth/login` | Đăng ký / đăng nhập |
| POST | `/auth/logout` | Đăng xuất |
| GET/POST | `/auth/password` | Đổi mật khẩu |
| GET | `/` | Tổng quan |
| GET | `/transactions` | Danh sách + lọc + phân trang |
| GET/POST | `/transactions/new`, `/transactions/<id>/edit` | Thêm / sửa giao dịch |
| POST | `/transactions/<id>/delete` | Xoá giao dịch |
| GET/POST | `/transactions/import` | Nhập CSV |
| GET | `/transactions/import/template.csv` | Tệp CSV mẫu |
| GET/POST | `/categories`, `/budgets`, `/recurring` | CRUD danh mục / ngân sách / định kỳ |
| POST | `/recurring/run` | Sinh giao dịch định kỳ đến hạn |
| GET | `/reports?from=&to=` | Báo cáo + biểu đồ |
| GET | `/reports/export.xlsx` | Xuất Excel |
| GET | `/api/stats/by-category`, `/api/stats/monthly`, `/api/stats/daily` | JSON cho Chart.js |

## 10. Định dạng CSV nhập giao dịch

Dòng đầu là tiêu đề, chấp nhận tên cột tiếng Việt hoặc tiếng Anh (tải tệp mẫu từ `/transactions/import/template.csv`):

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

## 11. Triển khai (Render / Railway)

`render.yaml` có sẵn cho Render Blueprint: dịch vụ web build bằng `requirements.txt`, chạy gunicorn qua `wsgi.py`, pin Python 3.13.12 và tự sinh `SECRET_KEY`; bạn chỉ cần khai báo `DATABASE_URL`.

1. Đưa code lên GitHub (không commit `.env`, `.venv`, file CSDL).
2. Tạo MySQL managed database, lấy connection URI.
3. Tạo Web Service từ `render.yaml` (hoặc dùng build/start command trong `render.yaml`/`Procfile`).
4. Đặt biến môi trường: `SECRET_KEY`, `DATABASE_URL` (hoặc `MYSQL_*`), `FLASK_DEBUG=0`.
5. Chạy một lần trên server (Render Shell): `flask --app run.py db upgrade` rồi `flask --app run.py seed-demo` (hoặc tạo tài khoản riêng). Gói free không hỗ trợ pre-deploy command nên migrate làm thủ công.
6. Kiểm tra `https://<domain>/auth/login`, đăng nhập tài khoản demo.

> MySQL 8 mặc định dùng `caching_sha2_password`; `requirements.txt` đã có `cryptography` để PyMySQL xác thực được.

## 12. Lưu ý kỹ thuật

- Tiền lưu bằng `Numeric(14,2)` và xử lý bằng `Decimal`; tổng tính bằng SQL `func.sum`. Mọi giá trị hiển thị (HTML, biểu đồ, Excel) đều dùng một định dạng `1.250.000 ₫`.
- MySQL 8 trả `OperationalError 3819` khi vi phạm CHECK (không phải `IntegrityError`), nên số tiền luôn được validate ở form trước khi ghi.
- Xoá danh mục bị chặn nếu còn giao dịch hoặc mẫu định kỳ; muốn xoá phải xử lý dữ liệu liên quan trước.
- Ngày giao dịch là kiểu `Date`, kỳ báo cáo tính theo tháng dương lịch; lọc ngày dùng `>= from` và `<= to`.
- Flash message tiếng Việt thống nhất: thông báo thành công dạng `Đã … thành công.`, lỗi nêu rõ lý do, dùng các level `success` / `warning` / `danger` / `info`.
- `SECRET_KEY` trong `.env` chỉ dùng khi phát triển; production phải đặt biến môi trường thật.
