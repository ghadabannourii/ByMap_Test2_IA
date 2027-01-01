"""
Use case : modification d'une offre par le commerçant.

Le commerçant peut éditer les champs structurés de l'offre
et les trois publications après la génération IA.

Règles métier appliquées :
- L'offre doit exister (sinon OfferNotFoundError → HTTP 404).
- Seuls les champs fournis dans le DTO sont mis à jour (patch partiel).
- Si l'offre était approved, elle repasse en pending_review
  automatiquement (règle encapsulée dans Offer.update_content()).
- Les avertissements sont recalculés après chaque modification.
- L'historique est mis à jour.
"""

from __future__ import annotations

import logging

from app.application.dto.offer_dto import (
    OfferRecordOutputDTO,
    UpdateOfferInputDTO,
)
from app.application.use_cases.get_offers import offer_to_dto
from app.domain.entities.offer import GeneratedOffer, Offer, Publications
from app.domain.repositories.offer_repository import IOfferRepository

logger = logging.getLogger(__name__)


class UpdateOfferUseCase:
    """
    Applique les modifications du commerçant sur une offre existante.

    Flux d'exécution :
        repository.get_by_id()     → Offer
            ↓
        _apply_patch()             → GeneratedOffer, Publications (nouveaux)
            ↓
        Offer.detect_warnings()    → list[str]
            ↓
        offer.update_content()     → mutation de l'entité (+ historique)
            ↓
        repository.save()          → Offer persistée
            ↓
        offer_to_dto()             → OfferRecordOutputDTO
    """

    def __init__(self, repository: IOfferRepository) -> None:
        self._repository = repository

    async def execute(
        self,
        offer_id: str,
        input_dto: UpdateOfferInputDTO,
    ) -> OfferRecordOutputDTO:
        """
        Args:
            offer_id:  Identifiant de l'offre à modifier.
            input_dto: Champs à mettre à jour (tous optionnels).

        Returns:
            OfferRecordOutputDTO avec les données mises à jour.

        Raises:
            OfferNotFoundError: Si offer_id n'existe pas.
            InvalidOfferFieldError: Si les nouvelles dates sont incohérentes.
        """
        # ── Récupération de l'offre existante ─────────────────────────────────
        offer = await self._repository.get_by_id(offer_id)

        # ── Application du patch partiel ──────────────────────────────────────
        new_offer, new_pubs = self._apply_patch(offer, input_dto)

        # ── Recalcul des avertissements ───────────────────────────────────────
        # On utilise le titre comme approximation de la description originale
        # (la description brute n'est pas conservée en base dans cette phase).
        warnings = Offer.detect_warnings(new_offer, new_offer.title)

        # ── Mutation de l'entité (gère le statut et l'historique) ─────────────
        offer.update_content(new_offer, new_pubs, warnings)

        # ── Persistance ───────────────────────────────────────────────────────
        saved = await self._repository.save(offer)

        logger.info(
            "UpdateOffer — id=%s status=%s missing=%d warnings=%d",
            saved.id,
            saved.status.value,
            len(saved.offer.missing_fields),
            len(saved.warnings),
        )

        return offer_to_dto(saved)

    # ── Méthode privée ────────────────────────────────────────────────────────

    @staticmethod
    def _apply_patch(
        offer: Offer,
        patch: UpdateOfferInputDTO,
    ) -> tuple[GeneratedOffer, Publications]:
        """
        Fusionne les champs du patch avec les valeurs actuelles de l'offre.

        Chaque champ du patch est appliqué seulement s'il est non-None.
        Les champs absents du patch conservent leur valeur actuelle.

        Retourne un nouveau GeneratedOffer et de nouvelles Publications
        (immuables — frozen dataclasses) sans modifier l'entité en place.
        """
        current = offer.offer

        new_offer = GeneratedOffer(
            title=patch.title if patch.title is not None else current.title,
            products=(
                tuple(patch.products)
                if patch.products is not None
                else current.products
            ),
            price=patch.price if patch.price is not None else current.price,
            discount=patch.discount if patch.discount is not None else current.discount,
            start_date=(
                patch.start_date
                if patch.start_date is not None
                else current.start_date
            ),
            end_date=(
                patch.end_date if patch.end_date is not None else current.end_date
            ),
            conditions=(
                tuple(patch.conditions)
                if patch.conditions is not None
                else current.conditions
            ),
        )

        current_pubs = offer.publications
        new_pubs = Publications(
            fr=(
                patch.publication_fr
                if patch.publication_fr is not None
                else current_pubs.fr
            ),
            ar=(
                patch.publication_ar
                if patch.publication_ar is not None
                else current_pubs.ar
            ),
            derja=(
                patch.publication_derja
                if patch.publication_derja is not None
                else current_pubs.derja
            ),
        )

        return new_offer, new_pubs
