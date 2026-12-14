# Personal Budget and Savings Planner (BudgetWise)

A full-stack, multi-user personal finance management web application built with **FastAPI**, **MySQL**, **SQLAlchemy**, **Alembic**, **HTML5/CSS3/Vanilla JS**, **Chart.js**, and an AI-powered financial assistant (**Budget Buddy**).

---

## Features

- **Multi-User Authentication & Security**: Registration, login, persistent server-side logout token revocation, bcrypt password hashing, JWT bearer/HTTP-only cookie sessions, profile & currency preferences, and password change.
- **Interactive Dashboard**: Real-time monthly income, expenses, available balance, cumulative balance, total savings, budget utilization, recent transactions, and Chart.js visualizations (category doughnut, income vs expense bar chart, monthly spending line chart) with month/year filtering.
- **Income & Expense Management**: Full CRUD with category tagging, validation on positive amounts and date ranges, search, category/date filtering, and sorting.
- **Budget Planner**: Overall monthly budget and per-category monthly limits with automatic recalculation on transaction changes and threshold alerts (80% warning, 100% exceeded).
- **Savings Planner**: Multiple savings goals with deposit contributions, remaining amount, completion percentage, progress bars, and estimated monthly savings required by deadline.
- **Transaction History**: Unified paginated ledger of all income and expense entries with search, type/category/date-range filters, and sorting.
- **Financial Analytics**: Multi-month (3/6/12-month) income vs expense comparison, net savings trend, top category analysis, and category share breakdown.
- **Budget Buddy AI Chatbot**: Hybrid architecture combining a deterministic Python financial calculation engine with external LLM integration (Gemini or OpenAI-compatible APIs via `.env`). Supports **"Should I Buy It?"** purchase affordability checks grounded strictly in verified database records.

---

## Project Structure

```text
personal-budget-planner/
├── backend/
│   ├── alembic/                  # Alembic migration environment and versions
│   ├── app/
│   │   ├── core/                 # Security (bcrypt, JWT) and exception handlers
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── routers/              # FastAPI REST endpoints
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Business logic, financial engine, LLM integration
│   │   ├── config.py             # Environment settings loader
│   │   ├── database.py           # SQLAlchemy engine & session setup
│   │   ├── dependencies.py       # Auth user resolution
│   │   └── main.py               # FastAPI app & frontend page routes
│   ├── migrations/
│   │   └── 001_initial_schema.sql
│   ├── scripts/
│   │   └── seed_db.py            # Development demo data seeder
│   └── tests/                    # Pytest integration & unit test suite
├── frontend/
│   ├── css/                      # Palette tokens, responsive layout, components
│   ├── js/                       # Fetch API client, auth guard, Chart.js, page modules
│   └── *.html                    # 12 responsive UI pages
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### 1. Create and Activate Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and update your MySQL credentials, `SECRET_KEY`, and optional `LLM_API_KEY`:

```powershell
Copy-Item .env.example .env
```

Key variables in `.env`:
- `SECRET_KEY`: Random string (at least 32 characters) for JWT signing.
- `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`: Your MySQL 8.0 connection settings.
- `LLM_PROVIDER`: `gemini` (default), `openai`, or `openai_compatible`.
- `LLM_API_KEY`: Your server-side LLM API key (kept out of frontend code).
- `LLM_MODEL`: e.g., `gemini-2.5-flash` or `gpt-4o-mini`.

### 3. Initialize MySQL Database & Run Migrations

Create the database and tables using the SQL migration:

```powershell
mysql -u root -p < backend/migrations/001_initial_schema.sql
```

Or run Alembic migrations from `backend/`:

```powershell
cd backend
..\venv\Scripts\alembic.exe upgrade head
cd ..
```

### 4. (Optional) Seed Development Demo Data

```powershell
python -m backend.scripts.seed_db
```

Demo accounts created:
- `aarav@example.com` / `DemoPass123`
- `meera@example.com` / `DemoPass123`

### 5. Run the Application

```powershell
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser. API docs are available at `http://127.0.0.1:8000/api/docs`.

---

## Running Tests

```powershell
pytest -v
```
