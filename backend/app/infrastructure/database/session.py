"""
Configuration de la session de base de données asynchrone.

Responsabilités :
- Créer l'engine async SQLAlchemy depuis l'URL de config.
- Fournir un SessionLocal (factory de sessions).
- Exposer get_db() — générateur async utilisé comme dépendance FastAPI.
- Exposer init_db() — crée les tables si elles n'existent pas (dev/test).
- Exposer close_db() — ferme l'engine proprement à l'arrêt.

Pourquoi async ?
SQLite classique (synchrone) bloquerait le thread Uvicorn pendant chaque
requête SQL. aiosqlite exécute les requêtes dans un thread séparé via
l'API async, laissant la boucle d'événements libres pour d'autres requêtes.

Architecture SQLAlchemy 2 async :
    create_async_engine()  →  AsyncEngine
    async_sessionmaker()   →  factory d'AsyncSession
    AsyncSession           →  contexte d'une requête HTTP
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.infrastructure.database.base import Base

logger = logging.getLogger(__name__)

# ── Engine ────────────────────────────────────────────────────────────────────
# L'engine est créé une seule fois au démarrage de l'application.
# echo=True en développement affiche les requêtes SQL dans les logs
# (désactivé en production pour éviter de polluer les logs).

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    """
    Retourne l'engine async, en le créant si nécessaire (lazy init).

    L'engine encapsule le pool de connexions.
    Pour SQLite : pool_pre_ping vérifie que la connexion est vivante.
    check_same_thread=False est requis pour SQLite en mode async.
    """
    global _engine
    if _engine is None:
        connect_args = {}
        if "sqlite" in settings.database_url:
            connect_args["check_same_thread"] = False

        _engine = create_async_engine(
            settings.database_url,
            echo=settings.is_development,
            connect_args=connect_args,
            pool_pre_ping=True,
        )
        logger.info("Database engine créé — url=%s", _mask_url(settings.database_url))
    return _engine


# ── Session factory ───────────────────────────────────────────────────────────
# async_sessionmaker crée des AsyncSession à la demande.
# expire_on_commit=False : les attributs restent accessibles après commit()
# sans déclencher un nouveau SELECT (important en async).

_SessionLocal: async_sessionmaker[AsyncSession] | None = None


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Retourne la factory de sessions, en la créant si nécessaire."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _SessionLocal


# ── Dépendance FastAPI ────────────────────────────────────────────────────────


async def get_db() -> AsyncSession:  # type: ignore[return]
    """
    Générateur async de session — dépendance injectable dans les routers FastAPI.

    Usage dans un router :
        from fastapi import Depends
        from app.infrastructure.database.session import get_db

        @router.get("/offers")
        async def list_offers(db: AsyncSession = Depends(get_db)):
            ...

    Le bloc try/finally garantit que la session est toujours fermée,
    même en cas d'exception dans le handler.
    Une session = une requête HTTP. Pas de partage entre requêtes.
    """
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Initialisation et fermeture ───────────────────────────────────────────────


async def init_db() -> None:
    """
    Crée toutes les tables définies dans Base.metadata si elles n'existent pas.

    Utilisé en développement et en tests. En production, on utilise
    Alembic pour les migrations versionnées.

    Appelé dans le lifespan de main.py au démarrage.
    """
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Tables de base de données initialisées.")


async def close_db() -> None:
    """
    Ferme l'engine et libère toutes les connexions du pool.
    Appelé dans le lifespan de main.py à l'arrêt.
    """
    global _engine, _SessionLocal
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _SessionLocal = None
        logger.info("Database engine fermé.")


# ── Utilitaire interne ────────────────────────────────────────────────────────


def _mask_url(url: str) -> str:
    """
    Masque le mot de passe dans l'URL de connexion pour les logs.
    sqlite:///./copilot_pro.db → sqlite:///./copilot_pro.db (pas de mdp)
    postgresql://user:secret@host/db → postgresql://user:***@host/db
    """
    if "@" in url:
        scheme, rest = url.split("://", 1)
        credentials, host_part = rest.split("@", 1)
        if ":" in credentials:
            user = credentials.split(":")[0]
            return f"{scheme}://{user}:***@{host_part}"
    return url
