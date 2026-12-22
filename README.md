# Demo gợi ý sản phẩm theo phiên

Backend dùng FastAPI (`src/demo_realbased/backend`), frontend dùng React + Vite (`src/demo_realbased/frontend`).

Cần có: [uv](https://docs.astral.sh/uv/) và Node.js 24.

## Cài đặt

```bash
uv sync
npm --prefix src/demo_realbased/frontend install
```

## Chạy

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
```
