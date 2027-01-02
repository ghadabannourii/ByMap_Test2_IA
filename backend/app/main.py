"""
Point d'entrée de l'application FastAPI.

Responsabilités :
- Créer et configurer l'instance FastAPI.
- Enregistrer le middleware CORS.
- Monter les routers de l'API.
- Exposer les endpoints de santé (health check).
- Initialiser le logging au démarrage.
"""

import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

# ── Compatibilité psycopg async sur Windows ───────────────────────────────────
# Python 3.8+ utilise ProactorEventLoop par défaut sur Windows.
# psycopg v3 async requiert SelectorEventLoop.
# Uvicorn avec --loop asyncio gère cela normalement, mais avec Python 3.14
# sur Windows il faut forcer la politique avant tout import asyncio.
if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import setup_logging
from app.infrastructure.database.session import close_db, init_db
from app.presentation.exception_handlers.handlers import register_exception_handlers
from app.presentation.api.v1.routers.offers import router as offers_router

# ── Logger de ce module ───────────────────────────────────────────────────────
logger = logging.getLogger(__name__)


# ── Lifespan (remplace les événements on_startup / on_shutdown dépréciés) ─────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Exécuté une fois au démarrage (avant le premier yield)
    et une fois à l'arrêt (après le yield).

    Phase démarrage : initialiser le logging, la base de données, etc.
    Phase arrêt     : fermer les connexions proprement.
    """
    # ── Démarrage ─────────────────────────────────────────────────────────────
    setup_logging()
    logger.info(
        "Copilot Pro backend démarré — env=%s  debug=%s  llm=%s",
        settings.app_env,
        settings.app_debug,
        settings.llm_provider,
    )
    await init_db()
    yield
    # ── Arrêt ─────────────────────────────────────────────────────────────────
    await close_db()
    logger.info("Copilot Pro backend arrêté.")


# ── Création de l'application ─────────────────────────────────────────────────
def create_app() -> FastAPI:
    """
    Factory function : construit et configure l'instance FastAPI.

    Utiliser une factory (plutôt qu'une variable globale nue) facilite
    les tests d'intégration qui ont besoin de recréer l'app avec une
    configuration différente.
    """
    app = FastAPI(
        title="Copilot Pro — AI Offer Assistant",
        description=(
            "Backend FastAPI pour la génération d'offres promotionnelles "
            "multilingues (FR / AR / Derja) assistée par IA, "
            "destiné aux commerçants tunisiens."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        # En production on pourrait désactiver /docs pour limiter l'exposition.
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    # ── Middleware CORS ───────────────────────────────────────────────────────
    # Permet au frontend (localhost:5173 en dev) d'appeler le backend.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────────────────────────────
    # Traduit les exceptions domaine en réponses HTTP JSON structurées.
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(offers_router, prefix="/api/v1")

    return app


# ── Instance globale ──────────────────────────────────────────────────────────
app = create_app()


# ── Endpoints de santé ────────────────────────────────────────────────────────
@app.get(
    "/health",
    tags=["Monitoring"],
    summary="Vérification de santé de l'API",
    response_description="Statut de l'application",
)
async def health_check() -> dict:
    """
    Endpoint de santé (health check).

    Retourne le statut de l'application, l'environnement actif
    et le fournisseur LLM configuré.

    Utilisé par :
    - Les outils de monitoring (uptime checks).
    - La CI/CD pour valider qu'un déploiement a réussi.
    - Les développeurs pour confirmer que le serveur tourne.
    """
    return {
        "status": "ok",
        "env": settings.app_env,
        "llm_provider": settings.llm_provider,
        "version": "0.1.0",
    }


@app.delete(
    "/admin/reset-offers",
    tags=["Admin"],
    include_in_schema=False,
)
async def reset_offers():
    """
    Endpoint admin temporaire — vide la table offers.
    À supprimer après usage.
    """
    from app.infrastructure.database.session import get_session_factory
    from sqlalchemy import text
    factory = get_session_factory()
    async with factory() as session:
        await session.execute(text("TRUNCATE TABLE offers RESTART IDENTITY"))
        await session.commit()
    return {"status": "ok", "message": "Table offers vidée."}


@app.get(
    "/",
    tags=["Monitoring"],
    summary="Racine de l'API",
    include_in_schema=False,
)
async def root() -> dict:
    """Redirige vers /docs pour faciliter la découverte de l'API."""
    return {
        "message": "Copilot Pro API — consultez /docs pour la documentation.",
        "docs": "/docs",
        "health": "/health",
    }
