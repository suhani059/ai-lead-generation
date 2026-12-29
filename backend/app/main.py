from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from backend.app.core.config import settings
from backend.app.core.database import Base, engine
import backend.app.models  # noqa: F401
from backend.app.api.routes.companies import router as companies_router
from backend.app.api.routes.people import router as people_router
from backend.app.api.routes.removal import router as removal_router
from backend.app.api.routes.search import router as search_router
from backend.app.api.routes.leads import router as leads_router
from backend.app.api.routes.email import router as email_router
from backend.app.api.routes.providers import router as providers_router

# Auto-create tables and ensure incremental SQLite columns exist for local dev
Base.metadata.create_all(bind=engine)
with engine.begin() as conn:
    inspector = inspect(conn)
    if "removal_requests" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("removal_requests")}
        if "verification_token" not in cols:
            conn.execute(
                text("ALTER TABLE removal_requests ADD COLUMN verification_token VARCHAR(128)")
            )

app = FastAPI(
    title="AI-Powered Lead Generation API",
    description="Production-quality MVP for discovering, verifying, and scoring B2B leads.",
    version="0.1.0",
)

# CORS middleware to allow cross-origin requests from our React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(companies_router, prefix="/api")
app.include_router(people_router, prefix="/api")
app.include_router(removal_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(leads_router, prefix="/api")
app.include_router(email_router, prefix="/api")
app.include_router(providers_router, prefix="/api")


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint to verify backend operational status."""
    return {
        "status": "healthy",
        "service": "ai-lead-generation-api",
        "version": "0.1.0",
    }
