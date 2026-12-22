# Demo gợi ý sản phẩm theo phiên

Cửa hàng thử nghiệm trên dữ liệu RetailRocket, gợi ý sản phẩm tiếp theo từ các thao tác trong phiên hiện tại.

- **Cửa hàng** và **chi tiết sản phẩm**: gợi ý bằng WSKNN (tìm các phiên quá khứ giống phiên hiện tại), content-based (so thuộc tính sản phẩm) điền các chỗ còn thiếu. Mỗi gợi ý có nhãn giải thích.
- **Phát lại phiên thật**: đi từng bước qua phiên của khách thật trong tập test, xem sản phẩm khách xem tiếp đứng thứ mấy trong 20 gợi ý.

RetailRocket mã hoá tên sản phẩm và danh mục, nên tên trong demo là giả lập (`offline_job/category_names.csv`). Giá lấy từ thuộc tính `790`, được suy ra là giá và không rõ đơn vị tiền. Mốc "hiện tại" của demo là 2015-09-08 00:00 UTC.

## Các phần

| Thư mục trong `src/demo_realbased` | Việc |
| --- | --- |
| `offline_job` | Dựng bảng tra từ dữ liệu gốc: phiên, thông tin sản phẩm, danh mục, sản phẩm giống nhau về thuộc tính |
| `backend` | FastAPI: nạp bảng tra vào RAM, giữ trạng thái phiên (xoá sau 30 phút không thao tác), tính gợi ý, ghi log sự kiện |
| `frontend` | React + Vite |

Dữ liệu nằm trong `data/` và không đưa vào git:

- `data/tables/<phiên bản>/`: bảng tra; file `data/tables/CURRENT` ghi phiên bản đang phục vụ.
- `data/event_log/<tên backend>.csv`: log sự kiện, cùng cột với `events.csv` của RetailRocket.

Cả hai cách chạy dưới đây đều cần có sẵn `data/tables`. Máy mới clone về thì chép thư mục này (khoảng 370 MB) từ máy đã có, hoặc làm theo mục "Dựng lại bảng tra".

## Chạy bằng Docker

nginx chia tải theo `session_id` cho hai backend, mỗi backend tốn khoảng 700 MB RAM.

```bash
docker compose up --build --wait
```

Giao diện ở <http://localhost:8080>. Tắt bằng `docker compose down`. Lệnh chạy được trong PowerShell ở gốc project, hoặc trong WSL nếu Docker Desktop đã bật tích hợp với bản WSL đang dùng.

## Chạy khi phát triển

Cần [uv](https://docs.astral.sh/uv/) và Node.js 24.

### Cài đặt

```bash
uv sync
npm --prefix src/demo_realbased/frontend install
```

### Mở server

Mở hai terminal ở gốc project:

```bash
uv run uvicorn demo_realbased.backend.main:app --app-dir src --reload --reload-dir src/demo_realbased/backend --port 8000
```

```bash
npm --prefix src/demo_realbased/frontend run dev
```

Giao diện ở <http://localhost:5173>, tài liệu API ở <http://localhost:8000/docs>.

## Kiểm tra

```bash
# Backend
uv run ruff check
uv run pyright
uv run pytest

# Frontend
npm --prefix src/demo_realbased/frontend run lint
npm --prefix src/demo_realbased/frontend run build
npm --prefix src/demo_realbased/frontend test

# Cả hệ thống, bằng trình duyệt thật; tự mở backend và frontend nếu chưa chạy
(cd src/demo_realbased/frontend && npx playwright install chromium-headless-shell)
npm --prefix src/demo_realbased/frontend run test:e2e
# Bản Docker đang chạy
E2E_BASE_URL=http://localhost:8080 npm --prefix src/demo_realbased/frontend run test:e2e
```

## Dựng lại bảng tra

Phần này cần nhiều RAM, nên chạy trên máy lớn hoặc Kaggle. `<gốc>` là thư mục chứa các file của bộ dữ liệu RetailRocket.

```bash
export PYTHONPATH=src
uv run python -m demo_realbased.offline_job.build_behavior_tables --raw <gốc> --out data/tables/2015-09-08
uv run python -m demo_realbased.offline_job.build_content_tables --raw <gốc> --out data/tables/2015-09-08
uv run python -m demo_realbased.backend.publish_tables data 2015-09-08
```

Bước tính sản phẩm giống nhau (lệnh thứ hai) lưu dần từng khối, chạy lại thì làm tiếp từ chỗ dừng. Lệnh cuối chấm lại WSKNN trên tập test; khớp kết quả trong notebook thì mới đưa phiên bản đó vào phục vụ.
