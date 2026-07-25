import time
import sqlite3
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
from .routers import (
    companies,
    screener,
    sectors,
    peers,
    portfolio,
    documents,
    valuation,
)

app = FastAPI(title="Nifty 100 Analytics API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api_logger")

START_TIME = time.time()
DB_PATH = "db/nifty100.db"


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    logger.info(f"{request.method} {request.url.path} - {duration:.4f}s")
    return response


app.include_router(companies.router, prefix="/api/v1")
app.include_router(screener.router, prefix="/api/v1")
app.include_router(sectors.router, prefix="/api/v1")
app.include_router(peers.router, prefix="/api/v1")
app.include_router(portfolio.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(valuation.router, prefix="/api/v1")


@app.get("/api/v1/health")
def health_check():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [r[0] for r in cursor.fetchall()]

    db_row_counts = {}
    for t in tables:
        # Avoid sqlite_sequence or similar internal tables
        if t.startswith("sqlite"):
            continue
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        db_row_counts[t] = cursor.fetchone()[0]

    conn.close()

    return {
        "status": "ok",
        "version": "1.0.0",
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "db_row_counts": db_row_counts,
    }
