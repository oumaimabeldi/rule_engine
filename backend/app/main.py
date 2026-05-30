from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.services.scheduler import mlops_scheduler


# ────────────────────────────────────────────────────────
# LIFESPAN — Démarrage et arrêt du scheduler
# ────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Hooks pour le cycle de vie de l'application."""
    # ── STARTUP ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("  Demarrage du scheduler MLOps...")
    print("=" * 60)
    mlops_scheduler.start()

    yield  # ← l'app tourne ici

    # ── SHUTDOWN ─────────────────────────────────────
    print("\n  Arret du scheduler MLOps...")
    mlops_scheduler.shutdown()


# ────────────────────────────────────────────────────────
# APP FastAPI
# ────────────────────────────────────────────────────────
app = FastAPI(
    title="Intelligent Rule Engine API",
    description="API for managing and executing business rules with AI assistance.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,   # ← AJOUT
)

# CORS (à restreindre en prod !)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclut toutes les routes de la version v1
app.include_router(api_router)


# Routes racine
@app.get("/")
def read_root():
    return {"message": "Welcome to the Intelligent Rule Engine API"}


@app.get("/health")
def health_check():
    return {"status": "ok"}