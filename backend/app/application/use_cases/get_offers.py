"""
Use cases de lecture des offres.

Deux use cases distincts selon le principe de responsabilité unique :
- GetOffersUseCase     → liste paginée avec filtre optionnel par statut
- GetOfferByIdUseCase  → récupération d'une offre par son identifiant

Ces use cases ne modifient aucune donnée (lecture seule).
Ils dépendent uniquement de IOfferRepository — jamais de SQLAlchemy.

Mapper centralisé :
    offer_to_dto() convertit Offer → OfferRecordOutputDTO.
    Tous les use cases de ce module l'utilisent pour garantir
    une sérialisation cohérente.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.application.dto.offer_dto import (
    BusinessInfoDTO,
    GeneratedOfferDTO,
    OfferHistoryEntryDTO,
    OfferRecordOutputDTO,
    OffersListOutputDTO,
    PublicationsDTO,
)
from app.domain.entities.offer import Offer
from app.domain.enums.offer_status import OfferStatus
from app.domain.repositories.offer_repository import IOfferRepository

logger = logging.getLogger(__name__)


# ── Mapper : Offer → OfferRecordOutputDTO ─────────────────────────────────────


def offer_to_dto(offer: Offer) -> OfferRecordOutputDTO:
    """
    Convertit une entité domaine Offer en OfferRecordOutputDTO sérialisable.

    Centraliser ce mapper ici évite de dupliquer la logique de conversion
    dans chaque use case. Tout changement de structure se fait en un seul endroit.

    Conversions appliquées :
    - date  → str ISO 8601 ("2027-02-01")
    - datetime → str ISO 8601 avec timezone
    - tuple → list  (les entités utilisent des tuples immuables)
    - OfferStatus → str (valeur de l'enum)
    """
    offer_dto = GeneratedOfferDTO(
        title=offer.offer.title,
        products=list(offer.offer.products),
        price=offer.offer.price,
        discount=offer.offer.discount,
        start_date=offer.offer.start_date.isoformat() if offer.offer.start_date else None,
        end_date=offer.offer.end_date.isoformat() if offer.offer.end_date else None,
        conditions=list(offer.offer.conditions),
    )

    publications_dto = PublicationsDTO(
        fr=offer.publications.fr,
        ar=offer.publications.ar,
        derja=offer.publications.derja,
    )

    business_dto = BusinessInfoDTO(
        business_name=offer.business.business_name,
        category=offer.business.category,
        city=offer.business.city,
    )

    history_dto = [
        OfferHistoryEntryDTO(label=h.label, date=h.timestamp.isoformat())
        for h in offer.history
    ]

    return OfferRecordOutputDTO(
        id=offer.id,
        business=business_dto,
        offer=offer_dto,
        publications=publications_dto,
        missing_fields=offer.offer.missing_fields,
        warnings=offer.warnings,
        status=offer.status.value,
        created_at=offer.created_at.isoformat(),
        updated_at=offer.updated_at.isoformat(),
        history=history_dto,
    )


# ── Use cases ─────────────────────────────────────────────────────────────────


class GetOffersUseCase:
    """
    Récupère la liste paginée des offres avec filtre optionnel par statut.

    Dépendances injectées :
    - repository : IOfferRepository — accès aux données

    Retourne un OffersListOutputDTO contenant les offres et les métadonnées
    de pagination (total, limit, offset, has_more).
    """

    def __init__(self, repository: IOfferRepository) -> None:
        self._repository = repository

    async def execute(
        self,
        status: Optional[OfferStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> OffersListOutputDTO:
        """
        Args:
            status: Filtre par statut. None = toutes les offres.
            limit:  Nombre maximum d'offres à retourner (max 100).
            offset: Décalage pour la pagination.

        Returns:
            OffersListOutputDTO avec items, total, limit, offset.
        """
        # Borne le limit pour éviter des requêtes abusives
        limit = min(limit, 100)

        offers, total = await self._repository.get_all(
            status=status,
            limit=limit,
            offset=offset,
        ), await self._repository.count(status=status)

        logger.debug(
            "GetOffers — status=%s limit=%d offset=%d total=%d",
            status.value if status else "all",
            limit,
            offset,
            total,
        )

        return OffersListOutputDTO(
            items=[offer_to_dto(o) for o in offers],
            total=total,
            limit=limit,
            offset=offset,
        )


class GetOfferByIdUseCase:
    """
    Récupère une offre unique par son identifiant.

    Lève OfferNotFoundError si l'identifiant n'existe pas.
    Cette exception est capturée par la couche présentation
    et traduite en réponse HTTP 404.
    """

    def __init__(self, repository: IOfferRepository) -> None:
        self._repository = repository

    async def execute(self, offer_id: str) -> OfferRecordOutputDTO:
        """
        Args:
            offer_id: Identifiant unique de l'offre.

        Returns:
            OfferRecordOutputDTO si l'offre existe.

        Raises:
            OfferNotFoundError: Si aucune offre ne correspond à offer_id.
        """
        offer = await self._repository.get_by_id(offer_id)

        logger.debug("GetOfferById — id=%s status=%s", offer.id, offer.status.value)

        return offer_to_dto(offer)
