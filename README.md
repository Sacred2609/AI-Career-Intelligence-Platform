# AI Career Intelligence Platform — Phase 1: Student Intelligence Profile (M1)

A production-ready, browser-accessible SaaS web application that creates a structured, evidence-backed digital profile for college students.

## Tech Stack
- **Frontend**: Next.js 15 (React 19), TypeScript, Tailwind CSS, Lucide React, Recharts
- **Backend**: Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Database**: PostgreSQL (with SQLite fallback for local testing)
- **Auth**: Email/Password with bcrypt hashing & JWT Bearer tokens

## Local Development Setup

### 1. Environment Variables
Copy `.env.example` to `.env` in the project root and update `DATABASE_URL`, `SYNC_DATABASE_URL`, and `SECRET_KEY`.

### 2. Backend Setup & Migrations
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/api/docs`.

### 3. Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\python -m pytest -v
```

### 4. Frontend Setup
Requires Node.js 20+ and npm:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.
