"""FastAPI application entrypoint serving REST APIs and frontend pages."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import get_settings
from backend.app.core.exceptions import register_exception_handlers
from backend.app.routers import auth, budgets, chat, dashboard, savings, transactions

settings = get_settings()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(savings.router)
app.include_router(dashboard.router)
app.include_router(chat.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


if FRONTEND_DIR.exists():
    css_dir = FRONTEND_DIR / "css"
    js_dir = FRONTEND_DIR / "js"
    if css_dir.exists():
        app.mount("/css", StaticFiles(directory=str(css_dir)), name="css")
    if js_dir.exists():
        app.mount("/js", StaticFiles(directory=str(js_dir)), name="js")

    PAGE_ROUTES = {
        "/": "index.html",
        "/index.html": "index.html",
        "/login": "login.html",
        "/login.html": "login.html",
        "/register": "register.html",
        "/register.html": "register.html",
        "/dashboard": "dashboard.html",
        "/dashboard.html": "dashboard.html",
        "/income": "income.html",
        "/income.html": "income.html",
        "/expenses": "expenses.html",
        "/expenses.html": "expenses.html",
        "/budgets": "budgets.html",
        "/budgets.html": "budgets.html",
        "/savings": "savings.html",
        "/savings.html": "savings.html",
        "/transactions": "transactions.html",
        "/transactions.html": "transactions.html",
        "/analytics": "analytics.html",
        "/analytics.html": "analytics.html",
        "/chatbot": "chatbot.html",
        "/chatbot.html": "chatbot.html",
        "/profile": "profile.html",
        "/profile.html": "profile.html",
    }

    for route_path, filename in PAGE_ROUTES.items():
        file_path = FRONTEND_DIR / filename

        def _make_handler(target: Path):
            def _serve_page() -> FileResponse:
                return FileResponse(target)

            return _serve_page

        app.add_api_route(
            route_path,
            _make_handler(file_path),
            methods=["GET"],
            include_in_schema=False,
        )
