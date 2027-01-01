"""
Injection de dépendances FastAPI.

Ce fichier est le câblage entre les couches : il instancie les use cases
avec leurs dépendances concrètes (repository SQLAlchemy, provider LLM)
et les expose comme dépendances FastAPI via Depends().

Principe du Dependency Injection en FastAPI :
    Les routes déclarent ce dont elles ont besoin (ex: GenerateOfferUseCase).
    FastAPI appelle automatiquement les fonctions marquées Depends()
    pour construire ces objets avant chaque requête.
    Cela garantit qu'une nouvelle session DB est créée par requête,
    et qu'elle est fermée proprement même en cas d'erreur.

Architecture de dépendances :
    get_db()                     → AsyncSession       (une par requête)
        ↓
    get_offer_repository()       → SQLAlchemyOfferRepository
        ↓
    get_generate_use_case()      → GenerateOfferUseCase
    get_update_use_case()        → UpdateOfferUseCase
    get_approve_use_case()       → ApproveOfferUseCase
    get_offers_use_case()        → GetOffersUseCase
    get_offer_by_id_use_case()   → GetOfferByIdUseCase

LLM Provider :
    get_llm_provider()  sélectionne Groq ou Ollama selon LLM_PROVIDER dans .env.
    Le provider est instancié par requête pour l'instant (sans état).
    En Phase 7, on pourra le mettre en cache au niveau application.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.approve_offer import ApproveOfferUseCase
from app.application.use_cases.generate_offer import GenerateOfferUseCase
from app.application.use_cases.get_offers import GetOfferByIdUseCase, GetOffersUseCase
from app.application.use_cases.update_offer import UpdateOfferUseCase
from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.infrastructure.repositories.sqlalchemy_offer_repo import (
    SQLAlchemyOfferRepository,
)

# ── Repository ────────────────────────────────────────────────────────────────


def get_offer_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SQLAlchemyOfferRepository:
    """
    Fournit un SQLAlchemyOfferRepository lié à la session de la requête courante.
    La session est injectée par FastAPI depuis get_db().
    """
    return SQLAlchemyOfferRepository(session)


# Type alias pour alléger les signatures des use cases
OfferRepoDep = Annotated[SQLAlchemyOfferRepository, Depends(get_offer_repository)]


# ── LLM Provider ──────────────────────────────────────────────────────────────


def get_llm_provider() -> "ILLMProvider":
    """
    Sélectionne et instancie le provider LLM selon LLM_PROVIDER dans .env.

    Valeurs possibles :
        groq   → GroqProvider  (API cloud, nécessite GROQ_API_KEY)
        ollama → OllamaProvider (inférence locale, nécessite Ollama installé)
        stub   → StubLLMProvider (sans appel réseau, pour les tests)

    Le use case ne sait jamais quel provider est actif.
    """
    from app.application.interfaces.llm_provider import ILLMProvider
    # Import dynamique de settings pour permettre le remplacement en test
    from app.core.config import settings as current_settings

    provider = current_settings.llm_provider.lower()

    if provider == "groq":
        from app.infrastructure.ai.providers.groq_provider import GroqProvider
        return GroqProvider()
    elif provider == "ollama":
        from app.infrastructure.ai.providers.ollama_provider import OllamaProvider
        return OllamaProvider()
    else:
        # "stub" ou toute valeur inconnue → stub (safe par défaut)
        from app.infrastructure.ai.providers.stub_provider import StubLLMProvider
        return StubLLMProvider()


LLMProviderDep = Annotated[object, Depends(get_llm_provider)]


# ── Use cases ─────────────────────────────────────────────────────────────────


def get_generate_use_case(
    repository: OfferRepoDep,
    llm_provider: LLMProviderDep,
) -> GenerateOfferUseCase:
    """Instancie GenerateOfferUseCase avec ses dépendances."""
    return GenerateOfferUseCase(repository=repository, llm_provider=llm_provider)


def get_update_use_case(repository: OfferRepoDep) -> UpdateOfferUseCase:
    """Instancie UpdateOfferUseCase."""
    return UpdateOfferUseCase(repository=repository)


def get_approve_use_case(repository: OfferRepoDep) -> ApproveOfferUseCase:
    """Instancie ApproveOfferUseCase."""
    return ApproveOfferUseCase(repository=repository)


def get_offers_use_case(repository: OfferRepoDep) -> GetOffersUseCase:
    """Instancie GetOffersUseCase."""
    return GetOffersUseCase(repository=repository)


def get_offer_by_id_use_case(repository: OfferRepoDep) -> GetOfferByIdUseCase:
    """Instancie GetOfferByIdUseCase."""
    return GetOfferByIdUseCase(repository=repository)


# ── Type aliases pour les routes ──────────────────────────────────────────────
# Ces alias allègent la signature des fonctions de route.
# Au lieu de :
#   use_case: GenerateOfferUseCase = Depends(get_generate_use_case)
# On écrit :
#   use_case: GenerateUseCaseDep

GenerateUseCaseDep = Annotated[GenerateOfferUseCase, Depends(get_generate_use_case)]
UpdateUseCaseDep = Annotated[UpdateOfferUseCase, Depends(get_update_use_case)]
ApproveUseCaseDep = Annotated[ApproveOfferUseCase, Depends(get_approve_use_case)]
GetOffersUseCaseDep = Annotated[GetOffersUseCase, Depends(get_offers_use_case)]
GetOfferByIdUseCaseDep = Annotated[GetOfferByIdUseCase, Depends(get_offer_by_id_use_case)]
