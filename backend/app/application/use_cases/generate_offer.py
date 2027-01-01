"""
Use case : génération d'une offre promotionnelle par l'IA.

C'est le use case central de Copilot Pro. Il orchestre :
1. Validation de l'entrée (description non vide, longueur minimale).
2. Appel au provider LLM pour extraire l'offre structurée.
3. Appel au provider LLM pour générer les trois publications.
4. Construction de l'entité Offer avec les données reçues.
5. Détection des avertissements (guardrails domaine).
6. Persistance via le repository.
7. Retour d'un OfferRecordOutputDTO.

Dépendances injectées (jamais instanciées ici) :
- IOfferRepository  → persistance
- ILLMProvider      → génération IA

Le use case ne sait pas si on utilise Groq, Ollama ou un mock.
Il ne sait pas si la base est SQLite ou PostgreSQL.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from app.application.dto.offer_dto import (
    GenerateOfferInputDTO,
    OfferRecordOutputDTO,
)
from app.application.interfaces.llm_provider import ILLMProvider
from app.application.use_cases.get_offers import offer_to_dto
from app.domain.entities.offer import (
    BusinessInfo,
    GeneratedOffer,
    Offer,
    OfferHistoryEntry,
    Publications,
)
from app.domain.enums.offer_status import OfferStatus
from app.domain.exceptions.offer_exceptions import InvalidOfferDescriptionError
from app.domain.repositories.offer_repository import IOfferRepository

logger = logging.getLogger(__name__)

# Longueur minimale d'une description pour qu'elle soit exploitable par le LLM
_DESCRIPTION_MIN_LENGTH = 10


class GenerateOfferUseCase:
    """
    Orchestre la génération complète d'une offre via le LLM.

    Flux d'exécution de execute() :
        input validation
            ↓
        llm.generate_offer()       → LLMOfferResult
            ↓
        llm.generate_publications() → LLMPublications
            ↓
        build domain entities      → Offer
            ↓
        Offer.detect_warnings()    → list[str]
            ↓
        repository.save()          → Offer (persistée)
            ↓
        offer_to_dto()             → OfferRecordOutputDTO
    """

    def __init__(
        self,
        repository: IOfferRepository,
        llm_provider: ILLMProvider,
    ) -> None:
        self._repository = repository
        self._llm = llm_provider

    async def execute(self, input_dto: GenerateOfferInputDTO) -> OfferRecordOutputDTO:
        """
        Génère une offre complète depuis la description du commerçant.

        Args:
            input_dto: Données du formulaire (business_name, category,
                       city, description).

        Returns:
            OfferRecordOutputDTO avec status=pending_review, prêt pour
            la validation par le commerçant.

        Raises:
            InvalidOfferDescriptionError: Description trop courte ou vide.
            ExternalServiceError: Le provider LLM ne répond pas correctement.
        """
        # ── Étape 1 : validation de l'entrée ──────────────────────────────────
        description = input_dto.description.strip()
        if len(description) < _DESCRIPTION_MIN_LENGTH:
            raise InvalidOfferDescriptionError(
                f"La description doit contenir au moins {_DESCRIPTION_MIN_LENGTH} "
                f"caractères (reçu : {len(description)})."
            )

        logger.info(
            "GenerateOffer — business=%r city=%r desc_len=%d",
            input_dto.business_name,
            input_dto.city,
            len(description),
        )

        # ── Étape 2 : extraction de l'offre structurée ────────────────────────
        llm_offer = await self._llm.generate_offer(
            business_name=input_dto.business_name,
            category=input_dto.category,
            city=input_dto.city,
            description=description,
        )

        # ── Étape 3 : génération des publications multilingues ─────────────────
        llm_pubs = await self._llm.generate_publications(
            business_name=input_dto.business_name,
            city=input_dto.city,
            offer=llm_offer,
        )

        # ── Étape 4 : construction des entités domaine ────────────────────────
        business = BusinessInfo(
            business_name=input_dto.business_name,
            category=input_dto.category,
            city=input_dto.city,
        )

        generated_offer = GeneratedOffer(
            title=llm_offer.title,
            products=tuple(llm_offer.products),
            price=llm_offer.price,
            discount=llm_offer.discount,
            start_date=llm_offer.start_date,
            end_date=llm_offer.end_date,
            conditions=tuple(llm_offer.conditions),
        )

        publications = Publications(
            fr=llm_pubs.fr,
            ar=llm_pubs.ar,
            derja=llm_pubs.derja,
        )

        # ── Étape 5 : détection des avertissements (guardrails) ───────────────
        warnings = Offer.detect_warnings(generated_offer, description)

        now = datetime.now(tz=timezone.utc)

        offer = Offer(
            id=f"offre-{uuid.uuid4().hex[:12]}",
            business=business,
            offer=generated_offer,
            publications=publications,
            # Toute offre IA démarre en pending_review — jamais en approved
            status=OfferStatus.PENDING_REVIEW,
            warnings=warnings,
            created_at=now,
            updated_at=now,
            history=[OfferHistoryEntry("Offre générée par l'IA")],
        )

        # ── Étape 6 : persistance ─────────────────────────────────────────────
        saved_offer = await self._repository.save(offer)

        logger.info(
            "GenerateOffer — saved id=%s missing=%d warnings=%d",
            saved_offer.id,
            len(saved_offer.offer.missing_fields),
            len(saved_offer.warnings),
        )

        # ── Étape 7 : retour du DTO ───────────────────────────────────────────
        return offer_to_dto(saved_offer)
