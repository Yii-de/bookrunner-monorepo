# BookRunner Monorepo

Hệ thống bán sách trực tuyến tích hợp gợi ý thông minh (BookRunner).

## Cấu trúc thư mục

```text
bookrunner-monorepo/
├── backend/    # Spring Boot 4.1.1 (Java 17), JPA, Security, JWT, Redis, MySQL
├── frontend/   # React 19, Vite 8, React Router 7, Axios, Recharts
├── recsys/     # Python FastAPI, Implicit ALS, TF-IDF CBF, Co-Purchase, Hybrid
└── docs/       # Tài liệu kiến trúc, thuật toán và roadmap
```

## Chạy nhanh

### 1. Backend
```bash
cd backend
./gradlew bootRun
```

### 2. RecSys AI Service
```bash
cd recsys
python -m venv venv
./venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --port 8000 --reload
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
