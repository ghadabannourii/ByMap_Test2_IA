"""
Use case : approbation d'une offre par le commerçant.

L'approbation est un acte explicite et délibéré du commerçant.
Elle ne peut jamais être déclenchée automatiquement par le système.

Règles métier appliquées (toutes encapsulées dans offer.approve()) :
- L'offre doit exister (sinon OfferNotFoundError → HTTP 404).
- Le statut doit être pending_review (pas draft, pas déjà approved).
- Tous les champs obligatoires doivent être renseignés.
- Aucun avertissement actif ne doit subsister.

Si l'offre est déjà approved, on retourne simplement l'état actuel
sans lever d'erreur (opération idempotente côté use case).
"""

from __future__ import annotations

import logging

from app.application.dto.offer_dto import OfferRecordOutputDTO
from app.application.use_cases.get_offers import offer_to_dto
from app.domain.enums.offer_status import OfferStatus
from app.domain.repositories.offer_repository import IOfferRepository

logger = logging.getLogger(__name__)


class ApproveOfferUseCase:
    """
    Déclenche la transition de statut pending_review → approved.

    Flux d'exécution :
        repository.get_by_id()  → Offer
            ↓
        offre déjà approved ?   → retour immédiat (idempotent)
            ↓
        offer.approve()         → lève CannotApproveOfferError si conditions non remplies
            ↓
        repository.save()       → Offer persistée avec statut approved
            ↓
        offer_to_dto()          → OfferRecordOutputDTO
    """

    def __init__(self, repository: IOfferRepository) -> None:
        self._repository = repository

    async def execute(self, offer_id: str) -> OfferRecordOutputDTO:
        """
        Args:
            offer_id: Identifiant de l'offre à approuver.

        Returns:
            OfferRecordOutputDTO avec status="approved".

        Raises:
            OfferNotFoundError:      Si offer_id n'existe pas.
            CannotApproveOfferError: Si les conditions d'approbation ne sont
                                     pas remplies (champs manquants, avertissements).
        """
        # ── Récupération ──────────────────────────────────────────────────────
        offer = await self._repository.get_by_id(offer_id)

        # ── Idempotence : déjà approuvée → on retourne sans modifier ──────────
        # Cela évite d'ajouter une entrée d'historique dupliquée si l'utilisateur
        # double-clique sur le bouton "Valider".
        if offer.status == OfferStatus.APPROVED:
            logger.debug("ApproveOffer — id=%s déjà approved, retour sans modification", offer_id)
            return offer_to_dto(offer)

        # ── Approbation (lève CannotApproveOfferError si conditions non remplies)
        offer.approve()

        # ── Persistance ───────────────────────────────────────────────────────
        saved = await self._repository.save(offer)

        logger.info(
            "ApproveOffer — id=%s status=%s",
            saved.id,
            saved.status.value,
        )

        return offer_to_dto(saved)
