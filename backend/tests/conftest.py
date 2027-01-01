"""
Fixtures partagées par tous les tests.

conftest.py est automatiquement chargé par pytest avant les tests.
Les fixtures définies ici sont disponibles dans tous les fichiers de test
sans import explicite.

Fixtures disponibles :
    sample_business_info   → BusinessInfo de test
    sample_generated_offer → GeneratedOffer complète (tous les champs)
    sample_publications    → Publications FR/AR/Derja
    sample_offer           → Offer complète en pending_review
    in_memory_db           → session SQLAlchemy sur base SQLite en mémoire
    offer_repository       → SQLAlchemyOfferRepository sur base en mémoire
    api_client             → httpx.AsyncClient branché sur l'app FastAPI (stub LLM)
"""

from __future__ import annotations

import os

# Forcer la configuration de test AVANT tout import de l'application
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["APP_DEBUG"] = "false"
os.environ["LLM_PROVIDER"] = "stub"

from datetime import date, datetime, timezone

import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.domain.entities.offer import (
    BusinessInfo,
    GeneratedOffer,
    Offer,
    OfferHistoryEntry,
    Publications,
)
from app.domain.enums.offer_status import OfferStatus
from app.infrastructure.database.base import Base
from app.infrastructure.database.models.offer_model import OfferModel  # noqa: F401
from app.infrastructure.repositories.sqlalchemy_offer_repo import SQLAlchemyOfferRepository


# ── Helpers ───────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


# ── Fixtures domaine ──────────────────────────────────────────────────────────


@pytest.fixture
def sample_business_info() -> BusinessInfo:
    return BusinessInfo(
        business_name="Pizza House",
        category="Pizzeria",
        city="Tunis",
    )


@pytest.fixture
def sample_generated_offer() -> GeneratedOffer:
    """Offre complète — tous les champs obligatoires renseignés."""
    return GeneratedOffer(
        title="Pizza thon : 2 achetées, 1 offerte",
        products=("Pizza thon", "Pizza 4 fromages"),
        price=12.5,
        discount="2 achetées, 1 offerte",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 28),
        conditions=("Sur présentation du flyer",),
    )


@pytest.fixture
def sample_publications() -> Publications:
    return Publications(
        fr="Offre spéciale chez Pizza House ! 🍕",
        ar="عرض خاص في بيتزا هاوس!",
        derja="Offre spéciale 3and Pizza House!",
    )


@pytest.fixture
def sample_offer(
    sample_business_info: BusinessInfo,
    sample_generated_offer: GeneratedOffer,
    sample_publications: Publications,
) -> Offer:
    """Offre complète en statut pending_review."""
    now = _now()
    return Offer(
        id="offre-test-001",
        business=sample_business_info,
        offer=sample_generated_offer,
        publications=sample_publications,
        status=OfferStatus.PENDING_REVIEW,
        warnings=[],
        created_at=now,
        updated_at=now,
        history=[OfferHistoryEntry("Offre générée par l'IA")],
    )


# ── Fixtures base de données ──────────────────────────────────────────────────


@pytest.fixture
async def in_memory_db():
    """
    Crée une base SQLite en mémoire et retourne une AsyncSession propre.
    La base est supprimée après chaque test (isolation garantie).
    """
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def offer_repository(in_memory_db: AsyncSession) -> SQLAlchemyOfferRepository:
    """Repository branché sur la base en mémoire."""
    return SQLAlchemyOfferRepository(in_memory_db)


# ── Fixture API (intégration) ─────────────────────────────────────────────────


@pytest.fixture
async def api_client():
    """
    Client HTTP branché directement sur l'app FastAPI (sans serveur réseau).
    Utilise une base SQLite en mémoire et le StubLLMProvider.

    Initialise le lifespan de l'app (init_db, etc.) avant les tests
    et le ferme proprement après.
    """
    # Recréer les settings avec la config de test
    from app.core import config as cfg
    cfg.settings = cfg.Settings()

    from app.main import app, lifespan
    from app.infrastructure.database import session as db_session

    # Réinitialiser le singleton engine pour pointer vers la base en mémoire
    db_session._engine = None
    db_session._SessionLocal = None

    async with lifespan(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            yield client
