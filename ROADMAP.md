# Roadmap BTL Python — "Ứng dụng web quản lý chi tiêu cá nhân"

- Thư mục gốc dự án: `D:\Projects\python-tren-lop\btl`
- Thời lượng gợi ý: 7 tuần (~10–14 giờ/tuần nếu làm 2–3 người)
- Mốc quan trọng: cuối tuần 2 chạy được app khung; tuần 4 xong CRUD + auth; tuần 5 xong biểu đồ + ngân sách; tuần 6 test; tuần 7 báo cáo + demo.

---

## 1. Lựa chọn công nghệ

| Thành phần | Lựa chọn chính | Phương án thay thế | Lý do |
|---|---|---|---|
| Ngôn ngữ | Python 3.13 (venv hiện có `python-tren-lop\.venv`) | Python 3.11/3.12 | Bám sát môn học |
| Framework | **Flask 3.x** + Blueprint | Django 5 | Flask nhỏ, dễ đọc, phù hợp BTL; Django nếu cần admin/auth sẵn |
| ORM | SQLAlchemy 2.x (Flask-SQLAlchemy 3.1) | Peewee, raw sqlite3 | Tự sinh query an toàn, dễ migration |
| CSDL | **MySQL 8** (`personal_finance`, `utf8mb4`) — chính; SQLite in-memory cho test | MariaDB, PostgreSQL | Cấu hình qua `MYSQL_*`/`DATABASE_URL`; schema tại `sql/schema_mysql.sql` |
| Driver MySQL | PyMySQL | mysqlclient | Thuần Python, cài được trên Windows không cần build tool |
| Migration | Alembic / Flask-Migrate | Xoá DB tạo lại | Tránh mất dữ liệu khi đổi schema |
| Form & CSRF | Flask-WTF (WTForms) | Tự viết + validate tay | Validate số tiền, ngày, CSRF token |
| Đăng nhập | Flask-Login + Werkzeug `generate_password_hash` | Session thủ công | Chuẩn, an toàn, ít code |
| Template | Jinja2 + Bootstrap 5 (CDN) | Tailwind CDN | Nhanh, đẹp, responsive |
| Biểu đồ | Chart.js 4 (CDN) | Plotly, matplotlib PNG | Client-side, dữ liệu qua JSON API |
| Test | pytest + pytest-flask | unittest | Fixture `app`, `client` gọn |
| Deploy | Render / Railway + gunicorn (Linux) hoặc `waitress` (Windows) | PythonAnywhere, VPS | Có URL demo nộp bài |

Thư viện bổ trợ nên dùng: `python-dotenv` (cấu hình), `openpyxl` (export Excel), `csv` stdlib (import), `python-dateutil` (khoảng ngày), `faker` (seed dữ liệu demo khi thuyết trình).

`requirements.txt` khởi điểm:

```
Flask==3.0.*
Flask-SQLAlchemy==3.1.*
Flask-Migrate==4.0.*
Flask-WTF==1.2.*
Flask-Login==0.6.*
SQLAlchemy==2.0.*
PyMySQL==1.*
python-dotenv==1.*
openpyxl==3.1.*
pytest==8.*
gunicorn==23.*
```

---

## 2. Phạm vi chức năng

### 2.1 Bắt buộc (chấm điểm chính)

1. **Tài khoản**: đăng ký, đăng nhập, đăng xuất, đổi mật khẩu. Mỗi user chỉ thấy dữ liệu của mình.
2. **Danh mục** (categories): CRUD danh mục thu/chi; có bộ danh mục mặc định seed sẵn (Ăn uống, Di chuyển, Hoá đơn, Lương, Thưởng...).
3. **Giao dịch** (transactions): thêm/sửa/xoá; trường số tiền, loại (thu/chi), danh mục, ngày, ghi chú, phương thức thanh toán; danh sách có phân trang, lọc theo khoảng ngày / danh mục / loại, tìm theo ghi chú.
4. **Dashboard**: tổng thu, tổng chi, số dư kỳ hiện tại; top 5 danh mục chi nhiều nhất; 5 giao dịch gần nhất.
5. **Báo cáo & biểu đồ**: biểu đồ tròn theo danh mục, cột theo tháng, đường xu hướng theo ngày; chọn khoảng thời gian; bảng tổng hợp.
6. **Ngân sách** (budgets): đặt hạn mức theo danh mục/tháng; hiển thị % đã dùng, cảnh báo khi vượt 80% và 100%.
7. **Phân quyền dữ liệu**: kiểm tra `user_id` ở mọi query (chống IDOR — sửa URL `/transactions/5/edit` của người khác).

### 2.2 Nâng cao (điểm cộng, làm sau khi phần bắt buộc chạy ổn)

- ✅ Import CSV sao kê ngân hàng (map cột, báo lỗi từng dòng).
- ✅ Export Excel báo cáo bằng `openpyxl`.
- ✅ Giao dịch định kỳ (tiền nhà, subscription) + sinh tự động đến hạn.
- ✅ Định dạng `1.250.000 ₫` (locale vi-VN).
- ⏳ Tìm kiếm nâng cao + lưu bộ lọc.
- ✅ Dark mode; responsive mobile cơ bản.
- ⏳ Biểu mẫu in báo cáo tháng (print CSS).

### 2.3 Không làm (ghi rõ trong báo cáo để tránh bị hỏi)

Đồng bộ ngân hàng thật, OCR hoá đơn, app mobile native, chat/chatbot, đa người dùng chung ví (shared wallet).

---

## 3. Thiết kế cơ sở dữ liệu

```sql
users
  id            INTEGER PK
  username      VARCHAR(50) UNIQUE NOT NULL
  email         VARCHAR(120) UNIQUE NOT NULL
  password_hash VARCHAR(255) NOT NULL
  currency      VARCHAR(3) DEFAULT 'VND'
  created_at    DATETIME

categories
  id        INTEGER PK
  user_id   INTEGER NULL FK users.id      -- NULL = danh mục mặc định dùng chung
  name      VARCHAR(50) NOT NULL
  type      VARCHAR(7) NOT NULL CHECK (type IN ('income','expense'))
  icon      VARCHAR(30)                    -- tên icon Bootstrap
  color     VARCHAR(7)                     -- #RRGGBB cho biểu đồ
  UNIQUE(user_id, name, type)

transactions
  id             INTEGER PK
  user_id        INTEGER NOT NULL FK users.id
  category_id    INTEGER NOT NULL FK categories.id
  type           VARCHAR(7) NOT NULL CHECK (type IN ('income','expense'))
  amount         NUMERIC(14,2) NOT NULL CHECK (amount > 0)
  note           VARCHAR(255)
  occurred_at    DATE NOT NULL              -- ngày phát sinh
  payment_method VARCHAR(20) DEFAULT 'cash' -- cash|bank|card|ewallet
  created_at     DATETIME
  updated_at     DATETIME
  INDEX (user_id, occurred_at), INDEX (user_id, category_id)

budgets
  id            INTEGER PK
  user_id       INTEGER NOT NULL FK users.id
  category_id   INTEGER NULL FK categories.id  -- NULL = ngân sách tổng
  period        VARCHAR(7) NOT NULL            -- '2026-11'
  amount_limit  NUMERIC(14,2) NOT NULL
  UNIQUE(user_id, category_id, period)

recurring_transactions          -- giai đoạn 5: mẫu giao dịch định kỳ
  id             INTEGER PK
  user_id        INTEGER NOT NULL FK users.id
  category_id    INTEGER NOT NULL FK categories.id
  type           VARCHAR(7) NOT NULL CHECK (type IN ('income','expense'))
  amount         NUMERIC(14,2) NOT NULL CHECK (amount > 0)
  note           VARCHAR(255)
  payment_method VARCHAR(20) DEFAULT 'cash'
  day_of_month   INTEGER NOT NULL CHECK (day_of_month BETWEEN 1 AND 28)
  start_date     DATE NOT NULL
  end_date       DATE NULL
  last_run       DATE NULL          -- ngày đã sinh gần nhất, chống trùng
  is_active      BOOLEAN NOT NULL
  INDEX (user_id, is_active)
```

Quy ước kỹ thuật:

- **Tiền**: dùng `Numeric(14,2)` + Python `Decimal`, không dùng `float`. Tính tổng bằng SQL `func.sum`, không cộng vòng lặp.
- **Ngày**: `occurred_at` là kiểu `Date`; lọc kỳ bằng `>= from_date` và `< to_date + 1 ngày`.
- **Xoá danh mục** đang có giao dịch: chặn (báo lỗi) hoặc chuyển giao dịch sang danh mục "Khác" — chọn 1 hướng và ghi vào báo cáo.
- **Kỳ báo cáo** luôn tính theo tháng dương lịch VN (`Asia/Ho_Chi_Minh`), không theo UTC.

Bảng hành vi (dùng cho báo cáo "kiểm thử chức năng"):

| Chức năng | Dữ liệu vào | Kết quả mong đợi |
|---|---|---|
| Thêm chi tiêu | 50.000đ, Ăn uống, hôm nay | Tổng chi +50.000, xuất hiện đầu danh sách |
| Sửa giao dịch của user khác | GET `/transactions/<id>/edit` | 403/404, không lộ dữ liệu |
| Ngân sách 1.000.000, đã chi 850.000 | Mở dashboard | Cảnh báo vàng "85%" |
| Xoá danh mục có giao dịch | POST delete | Bị chặn kèm thông báo |
| Lọc 01/11–30/11 | Chọn khoảng ngày | Chỉ hiện giao dịch trong khoảng |
| Nhập CSV có dòng lỗi | 2 dòng đúng + 1 dòng sai tiền | 2 giao dịch được tạo, báo lỗi đúng số dòng |
| Nhập CSV danh mục người khác | Tên danh mục của user khác | Báo lỗi, không tạo giao dịch |
| Mẫu định kỳ đến hạn | Mở Tổng quan / Định kỳ | Sinh đúng 1 giao dịch/kỳ, mở lại không trùng |

---

## 4. Cấu trúc thư mục đích

```
btl/
├─ run.py                     # entry point: from app import create_app
├─ requirements.txt
├─ .env.example               # SECRET_KEY, MYSQL_*, DATABASE_URL, FLASK_DEBUG
├─ .gitignore                 # .venv/, instance/, __pycache__/, .env
├─ README.md                  # cách cài & chạy
├─ sql/schema_mysql.sql       # schema MySQL 8 + stamp Alembic (tuỳ chọn)
├─ app/
│  ├─ __init__.py             # create_app() factory, đăng ký blueprint, CLI seed
│  ├─ config.py               # Config / DevConfig / TestConfig
│  ├─ extensions.py           # db, migrate, login_manager, csrf
│  ├─ models.py               # User, Category, Transaction, Budget
│  ├─ auth/                   # routes.py, forms.py
│  ├─ main/                   # dashboard, trang chủ
│  ├─ transactions/           # routes.py, forms.py, filters.py
│  ├─ budgets/                # routes.py, forms.py
│  ├─ reports/                # routes.py (+ export)
│  ├─ api/                    # routes.py trả JSON cho Chart.js
│  ├─ templates/
│  │  ├─ base.html
│  │  ├─ components/_navbar.html, _flash.html, _pagination.html
│  │  ├─ auth/login.html, register.html
│  │  ├─ transactions/list.html, form.html
│  │  ├─ budgets/list.html, form.html
│  │  └─ reports/index.html
│  ├─ static/css/app.css, static/js/charts.js
│  └─ cli.py                  # flask seed-demo, flask create-admin
├─ migrations/                # Flask-Migrate sinh ra
├─ tests/
│  ├─ conftest.py             # fixture app/client/db, user đã đăng nhập
│  ├─ test_auth.py
│  ├─ test_transactions.py
│  ├─ test_budgets.py
│  └─ test_reports.py
└─ instance/app.db            # tuỳ chọn: SQLite cho dev/test (KHÔNG commit)
```

---

## 5. Lộ trình theo giai đoạn

### Giai đoạn 0 — Chuẩn bị (2–3 ngày)

Việc cần làm:

1. Chốt phạm vi theo mục 2, viết 1 trang "yêu cầu chức năng" (dùng luôn cho chương 1 báo cáo).
2. Tạo venv riêng trong `btl` để không lẫn bài tập lớp:
   `py -3.13 -m venv .venv` → `.\.venv\Scripts\Activate.ps1`.
3. `pip install flask flask-sqlalchemy flask-migrate flask-wtf flask-login python-dotenv openpyxl pytest` rồi `pip freeze > requirements.txt`.
4. `git init`, tạo `.gitignore`, commit đầu tiên. Commit nhỏ theo từng chức năng.
5. Dựng `run.py` + `create_app()` trả về "Hello BTL" chạy được ở `http://127.0.0.1:5000`.

**Định nghĩa hoàn thành**: `flask run` chạy, repo có commit, venv cô lập.

### Giai đoạn 1 — Phân tích & thiết kế (3–4 ngày)

1. Vẽ use case tổng quát (PlantUML/draw.io): Guest, User.
2. Chốt ERD theo mục 3; viết `models.py` + chạy `flask db init/migrate/upgrade` để DB thật khớp thiết kế.
3. Vẽ wireframe 6 màn: Login, Dashboard, Danh sách giao dịch, Form giao dịch, Ngân sách, Báo cáo.
4. Lập **route map** (dưới đây) — dùng làm checklist code.
5. Viết `cli.py seed-demo`: 1 user demo, ~15 danh mục, ~200 giao dịch 3 tháng để có biểu đồ đẹp khi demo.

Route map:

| Method | URL | Chức năng |
|---|---|---|
| GET/POST | `/auth/register`, `/auth/login` | Đăng ký/đăng nhập |
| POST | `/auth/logout` | Đăng xuất |
| GET | `/` | Dashboard |
| GET | `/transactions` | Danh sách + lọc + phân trang |
| GET/POST | `/transactions/new` | Thêm |
| GET/POST | `/transactions/<id>/edit` | Sửa |
| POST | `/transactions/<id>/delete` | Xoá (POST, có CSRF) |
| GET/POST | `/transactions/import` | Nhập CSV, báo lỗi từng dòng |
| GET | `/transactions/import/template.csv` | Tải tệp CSV mẫu |
| GET/POST | `/categories`, `/categories/new`, `/categories/<id>/edit` | CRUD danh mục |
| GET/POST | `/budgets`, `/budgets/new`, `/budgets/<id>/edit` | CRUD ngân sách |
| GET/POST | `/recurring`, `/recurring/new`, `/recurring/<id>/edit` | CRUD mẫu định kỳ |
| POST | `/recurring/run` | Sinh giao dịch định kỳ đến hạn |
| GET | `/reports?from=&to=` | Trang báo cáo |
| GET | `/reports/export.xlsx` | Export Excel |
| GET | `/api/stats/by-category?from=&to=` | JSON cho biểu đồ tròn |
| GET | `/api/stats/monthly?year=` | JSON cho biểu đồ cột |
| GET | `/api/stats/daily?from=&to=` | JSON cho biểu đồ đường |

**Định nghĩa hoàn thành**: DB migrate được từ trống, ERD + wireframe + route map có trong báo cáo.

### Giai đoạn 2 — Khung ứng dụng + Auth (4–5 ngày)

1. `extensions.py`: khởi tạo `db`, `migrate`, `login_manager`, `csrf` (tránh import vòng).
2. `create_app()`: load config từ `.env`, init extensions, `db.create_all()` chỉ ở dev, đăng ký blueprint, `user_loader`.
3. Blueprint `auth`: form đăng ký (validate username/email trùng, mật khẩu ≥ 8), đăng nhập, logout, `next` redirect an toàn (chỉ path nội bộ).
4. `base.html` + navbar: hiện tên user, menu, flash message; chặn cache trang sau khi logout.
5. Decorator `@login_required` cho toàn bộ blueprint nghiệp vụ; mọi query lọc `user_id=current_user.id`.

**Định nghĩa hoàn thành**: đăng ký → đăng nhập → vào dashboard trống → logout; test tay 2 user không thấy dữ liệu nhau.

### Giai đoạn 3 — CRUD giao dịch + danh mục (6–8 ngày)

1. Model + form giao dịch: `DecimalField`, `DateField` mặc định hôm nay, select danh mục lọc theo `type`, validate danh mục thuộc user.
2. Danh sách: query cơ bản + lọc (from, to, category, type, keyword), sắp xếp `occurred_at DESC, id DESC`, phân trang 20 dòng (`db.paginate`).
3. Thêm/sửa/xoá theo mẫu **PRG** (Post → Redirect → Get), flash thông báo.
4. CRUD danh mục + chặn xoá khi còn giao dịch.
5. Dashboard: 3 card tổng thu/chi/số dư tháng hiện tại, top danh mục, 5 giao dịch gần nhất — tính bằng 3–4 query aggregate.

**Định nghĩa hoàn thành**: luồng thêm/sửa/xoá/lọc chạy đúng, không lỗi 500, số liệu dashboard khớp tổng tay.

### Giai đoạn 4 — Báo cáo, biểu đồ, ngân sách (5–7 ngày)

1. `/api/stats/by-category`: `GROUP BY category` trả `{labels, values, colors}`.
2. `/api/stats/monthly`: `GROUP BY strftime('%Y-%m')` cho 12 tháng của năm chọn.
3. `reports/index.html`: form chọn khoảng ngày, 2 canvas Chart.js, bảng tổng hợp (thu, chi, chênh lệch, %).
4. Ngân sách: CRUD theo `period='YYYY-MM'`; tính `spent` bằng query tổng theo `category_id` + khoảng tháng; thanh tiến độ Bootstrap, class `bg-warning` ≥80%, `bg-danger` ≥100%.
5. Kiểm tra hiệu năng: thêm index đã thiết kế; tránh N+1 bằng `joinedload`/`selectinload`.

**Định nghĩa hoàn thành**: biểu đồ khớp số liệu bảng; vượt ngân sách hiện cảnh báo đỏ; đổi khoảng ngày biểu đồ cập nhật.

### Giai đoạn 5 — Chức năng nâng cao (3–5 ngày, tuỳ thời gian)

Đã hoàn thành: export Excel (giai đoạn 4), import CSV, giao dịch định kỳ, dark mode. Còn lại (tuỳ thời gian): lưu bộ lọc, print CSS báo cáo tháng.

### Giai đoạn 6 — Kiểm thử (4–5 ngày)

1. `conftest.py`: `TestConfig` dùng SQLite in-memory (`sqlite:///:memory:`), fixture `app`, `client`, `auth_client` (đã login), `sample_data`.
2. Test bắt buộc:
   - Auth: đăng ký trùng username, sai mật khẩu, truy cập dashboard khi chưa login → 302.
   - Giao dịch: tạo hợp lệ, amount ≤ 0 bị từ chối, sửa/xoá giao dịch người khác → 403/404.
   - Ngân sách: tính đúng % đã dùng, cảnh báo đúng ngưỡng.
   - API: JSON đúng schema, tổng khớp dữ liệu seed.
3. Đo coverage: `pytest --cov=app` — hiện **109 test, 93%** (mục tiêu ≥60% phần routes/models).
4. Kiểm thử thủ công theo bảng hành vi ở mục 3; ghi lại kết quả làm phụ lục báo cáo.

**Định nghĩa hoàn thành**: `pytest` xanh toàn bộ, không test nào bị skip vô lý.

### Giai đoạn 7 — Hoàn thiện, triển khai, báo cáo (4–5 ngày)

1. Dọn code: xoá `print`, thống nhất flash message tiếng Việt, format tiền `1.250.000 ₫`.
2. `README.md`: yêu cầu, cài đặt, biến môi trường, lệnh migrate/seed, tài khoản demo, ảnh chụp màn hình.
3. Deploy: `gunicorn -w 2 "app:create_app()"` trên Render; đặt `SECRET_KEY` trong env; chạy migrate + seed trên server; đổi `DATABASE_URL` sang Postgres nếu có.
4. Báo cáo: mở đầu, khảo sát, phân tích, thiết kế (ERD, use case, wireframe), triển khai (ảnh code chính), kiểm thử (bảng test + coverage), kết luận & hướng phát triển. Chèn ảnh chụp 6 màn hình chính.
5. Slide 8–10 trang + kịch bản demo 5 phút: đăng nhập → thêm giao dịch → xem dashboard → đặt ngân sách vượt hạn mức → xem biểu đồ → export.

**Định nghĩa hoàn thành**: URL demo chạy được, repo sạch, báo cáo + slide xong trước hạn 2 ngày.

---

## 6. Bảng tiến độ tổng hợp

| Tuần | Giai đoạn | Sản phẩm bàn giao | Mốc kiểm tra |
|---|---|---|---|
| 1 | 0 + 1 | Phạm vi, ERD, wireframe, skeleton chạy | App "Hello" + DB migrate |
| 2 | 2 | Auth hoàn chỉnh, base layout | 2 user tách dữ liệu |
| 3 | 3 (nửa) | CRUD giao dịch + lọc + phân trang | Thêm/sửa/xoá đúng |
| 4 | 3 (nửa) | CRUD danh mục + dashboard | Số liệu dashboard khớp |
| 5 | 4 | Biểu đồ + báo cáo + ngân sách | Cảnh báo ngân sách đúng |
| 6 | 5 + 6 | Nâng cao + pytest xanh | Coverage ≥60% |
| 7 | 7 | Deploy + báo cáo + slide | Demo 5 phút trôi chảy |

Dự phòng: nếu tụt tiến độ, cắt mục 2.2 (nâng cao) trước, **không cắt** kiểm thử và phân quyền dữ liệu.

---

## 7. Rủi ro & cách xử lý

| Rủi ro | Dấu hiệu | Xử lý |
|---|---|---|
| Import vòng (circular import) | `RuntimeError` khi `flask run` | Tách `extensions.py`, dùng app factory |
| Sai số tiền do float | Tổng lệch vài đồng | `Numeric` + `Decimal`, không `float()` |
| Lộ dữ liệu user khác | Đổi ID trên URL vẫn xem được | Filter `user_id` ở mọi query + test IDOR |
| Biểu đồ trống | API trả 500/JSON sai | Log response, test API riêng bằng `curl` |
| Migration hỏng | `alembic` báo lỗi revision | Ở dev: `DROP DATABASE` rồi tạo lại + `flask db upgrade`; không sửa tay file migration |
| Trễ do làm nâng cao quá sớm | Tuần 5 chưa có ngân sách | Khoá phạm vi, chỉ mở mục 2.2 sau tuần 5 |
| Mất code | Không có commit | Commit mỗi 1–2 giờ làm việc thật; push cuối ngày |

---

## 8. Checklist tự chấm trước khi nộp

- [x] 7 chức năng bắt buộc chạy đúng, không lỗi 500.
- [x] Dữ liệu 2 tài khoản hoàn toàn tách biệt (đã có test IDOR).
- [x] Tổng tiền dùng `Decimal`, hiển thị đúng định dạng VN.
- [x] Có ít nhất 15 test tự động, `pytest` xanh (109 test, coverage 93%).
- [x] Có ERD, use case, wireframe, bảng test trong báo cáo.
- [x] `README.md` đủ để người khác chạy lại từ đầu.
- [x] Có tài khoản demo `demo / demo12345` tại `http://127.0.0.1:5000`.
- [x] Có báo cáo Word + slide 10 trang + ảnh chụp màn hình trong `docs/`.
- [ ] Có URL demo công khai (cần tài khoản Render/Railway + database MySQL để deploy).
- [x] Có repo git địa phương với commit ban đầu (`b297331`); chưa push vì chưa có remote.
- [x] `.gitignore` loại `.venv/`, `instance/`, `.env`.
- [x] Không hard-code `SECRET_KEY` (lấy từ env, dev sinh ngẫu nhiên), không commit file DB.

---

## 9. Nhật ký tiến độ

| Giai đoạn | Trạng thái | Ghi chú |
|---|---|---|
| 0. Chuẩn bị | ✅ | venv, requirements, skeleton Flask, MySQL + PyMySQL |
| 1. Phân tích & thiết kế | ✅ | models.py, migration `6a186b278893`, 6 wireframe, file Word thiết kế |
| 2. Khung + Auth | ✅ | đăng ký/đăng nhập/đăng xuất/đổi mật khẩu, layout Bootstrap, 20 test pytest |
| 3. CRUD giao dịch + danh mục | ✅ | CRUD + lọc + phân trang, 11 danh mục mặc định, dashboard KPI thật, 49 test pytest |
| 4. Báo cáo + biểu đồ + ngân sách | ✅ | 3 API JSON + Chart.js, báo cáo + xuất Excel, ngân sách theo tháng, 72 test pytest |
| 5. Nâng cao | ✅ | import CSV + tệp mẫu, giao dịch định kỳ (migration `9c1f4d2b7a10`), dark mode; xuất Excel đã xong ở giai đoạn 4 |
| 6. Kiểm thử đầy đủ | ✅ | 109 test, coverage 93%, gồm test import CSV, định kỳ và CLI |
| 7. Deploy + báo cáo | 🟡 | README, `wsgi.py`, `Procfile`, `render.yaml`, seed-demo, báo cáo Word + slide xong; đã `git init` + commit `b297331`; dọn debug trong `run.py`, thêm `cryptography` cho MySQL 8, pin Python 3.13.12 trong `render.yaml`, định dạng tiền trong Excel. Còn: thêm remote/push và tạo URL demo (cần tài khoản deploy; migrate trên server làm thủ công vì gói free không có pre-deploy command) |

Lệnh kiểm tra nhanh:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m flask --app run.py db check
.\.venv\Scripts\python.exe -m flask --app run.py seed-demo
.\.venv\Scripts\python.exe -m flask --app run.py run-recurring
.\.venv\Scripts\python.exe run.py
```

