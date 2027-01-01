"""
Implémentation concrète de IOfferRepository avec SQLAlchemy async.

Ce fichier est le seul endroit de l'application où SQLAlchemy est utilisé
pour persister les offres. Il implémente le contrat défini dans le domaine.

Deux responsabilités distinctes, bien séparées :
1. Mappers (entité ↔ modèle) — traduction pure de données, pas de SQL.
2. Repository (CRUD) — requêtes SQL via AsyncSession.

Mappers :
    _model_to_entity(model)  →  Offer
    _entity_to_model(offer)  →  OfferModel (nouvelle instance)
    _update_model(model, offer) → met à jour un modèle existant en place

Sérialisation JSON :
    products, conditions, warnings, history sont stockés en TEXT JSON.
    json.dumps() à l'écriture, json.loads() à la lecture.
"""

from __future__ import annotations

import json
import logging
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.offer import (
    BusinessInfo,
    GeneratedOffer,
    Offer,
    OfferHistoryEntry,
    Publications,
)
from app.domain.enums.offer_status import OfferStatus
from app.domain.exceptions.offer_exceptions import OfferNotFoundError
from app.domain.repositories.offer_repository import IOfferRepository
from app.infrastructure.database.models.offer_model import OfferModel

logger = logging.getLogger(__name__)


# ── Mappers ───────────────────────────────────────────────────────────────────


def _model_to_entity(model: OfferModel) -> Offer:
    """
    Convertit un OfferModel SQLAlchemy en entité domaine Offer.

    Désérialise les champs JSON (products, conditions, warnings, history).
    Reconstruit les objets valeurs (BusinessInfo, GeneratedOffer, etc.)
    depuis les colonnes plates du modèle.
    """
    # Désérialisation JSON
    products: list[str] = json.loads(model.offer_products or "[]")
    conditions: list[str] = json.loads(model.offer_conditions or "[]")
    warnings: list[str] = json.loads(model.warnings or "[]")
    history_raw: list[dict] = json.loads(model.history or "[]")

    # Reconstruction des dates (TEXT ISO → date Python)
    start_date = (
        date.fromisoformat(model.offer_start_date)
        if model.offer_start_date
        else None
    )
    end_date = (
        date.fromisoformat(model.offer_end_date)
        if model.offer_end_date
        else None
    )

    # Reconstruction des timestamps (TEXT ISO → datetime avec timezone)
    created_at = datetime.fromisoformat(model.created_at)
    updated_at = datetime.fromisoformat(model.updated_at)

    # Reconstruction de l'historique
    history = [
        OfferHistoryEntry(
            label=entry["label"],
            timestamp=datetime.fromisoformat(entry["date"]),
        )
        for entry in history_raw
    ]

    return Offer(
        id=model.id,
        business=BusinessInfo(
            business_name=model.business_name,
            category=model.business_category,
            city=model.business_city,
        ),
        offer=GeneratedOffer(
            title=model.offer_title,
            products=tuple(products),
            price=model.offer_price,
            discount=model.offer_discount,
            start_date=start_date,
            end_date=end_date,
            conditions=tuple(conditions),
        ),
        publications=Publications(
            fr=model.publication_fr,
            ar=model.publication_ar,
            derja=model.publication_derja,
        ),
        status=OfferStatus(model.status),
        warnings=warnings,
        created_at=created_at,
        updated_at=updated_at,
        history=history,
    )


def _entity_to_model(offer: Offer) -> OfferModel:
    """
    Crée un nouveau OfferModel depuis une entité domaine Offer.

    Sérialise les champs complexes en JSON TEXT.
    Convertit les dates en strings ISO 8601.
    """
    return OfferModel(
        id=offer.id,
        business_name=offer.business.business_name,
        business_category=offer.business.category,
        business_city=offer.business.city,
        offer_title=offer.offer.title,
        offer_products=json.dumps(list(offer.offer.products), ensure_ascii=False),
        offer_price=offer.offer.price,
        offer_discount=offer.offer.discount,
        offer_start_date=(
            offer.offer.start_date.isoformat() if offer.offer.start_date else None
        ),
        offer_end_date=(
            offer.offer.end_date.isoformat() if offer.offer.end_date else None
        ),
        offer_conditions=json.dumps(
            list(offer.offer.conditions), ensure_ascii=False
        ),
        publication_fr=offer.publications.fr,
        publication_ar=offer.publications.ar,
        publication_derja=offer.publications.derja,
        warnings=json.dumps(offer.warnings, ensure_ascii=False),
        status=offer.status.value,
        history=json.dumps(
            [h.to_dict() for h in offer.history], ensure_ascii=False
        ),
        created_at=offer.created_at.isoformat(),
        updated_at=offer.updated_at.isoformat(),
    )


def _update_model(model: OfferModel, offer: Offer) -> None:
    """
    Met à jour un modèle existant en place depuis une entité Offer.

    Utilisé par save() quand l'offre existe déjà (UPDATE vs INSERT).
    Modifie uniquement les champs susceptibles de changer après création.
    """
    model.offer_title = offer.offer.title
    model.offer_products = json.dumps(list(offer.offer.products), ensure_ascii=False)
    model.offer_price = offer.offer.price
    model.offer_discount = offer.offer.discount
    model.offer_start_date = (
        offer.offer.start_date.isoformat() if offer.offer.start_date else None
    )
    model.offer_end_date = (
        offer.offer.end_date.isoformat() if offer.offer.end_date else None
    )
    model.offer_conditions = json.dumps(
        list(offer.offer.conditions), ensure_ascii=False
    )
    model.publication_fr = offer.publications.fr
    model.publication_ar = offer.publications.ar
    model.publication_derja = offer.publications.derja
    model.warnings = json.dumps(offer.warnings, ensure_ascii=False)
    model.status = offer.status.value
    model.history = json.dumps(
        [h.to_dict() for h in offer.history], ensure_ascii=False
    )
    model.updated_at = offer.updated_at.isoformat()


# ── Repository ────────────────────────────────────────────────────────────────


class SQLAlchemyOfferRepository(IOfferRepository):
    """
    Implémentation concrète de IOfferRepository utilisant SQLAlchemy async.

    Reçoit une AsyncSession par injection de dépendance (une par requête HTTP).
    Toutes les opérations sont async pour ne pas bloquer la boucle d'événements.

    Chaque méthode suit le même pattern :
        1. Construire la requête SQLAlchemy (select / merge / delete).
        2. Exécuter via self._session.
        3. Mapper le résultat (modèle → entité ou entité → modèle).
        4. Lever une exception domaine si la ressource est introuvable.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, offer_id: str) -> Offer:
        """
        Récupère une offre par son identifiant.
        Lève OfferNotFoundError si introuvable.
        """
        result = await self._session.execute(
            select(OfferModel).where(OfferModel.id == offer_id)
        )
        model = result.scalar_one_or_none()

        if model is None:
            raise OfferNotFoundError(offer_id)

        return _model_to_entity(model)

    async def get_all(
        self,
        status: OfferStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Offer]:
        """
        Récupère la liste des offres triées par date de création décroissante.
        Filtre par statut si fourni. Pagination via limit/offset.
        """
        query = select(OfferModel).order_by(OfferModel.created_at.desc())

        if status is not None:
            query = query.where(OfferModel.status == status.value)

        query = query.limit(limit).offset(offset)

        result = await self._session.execute(query)
        models = result.scalars().all()

        return [_model_to_entity(m) for m in models]

    async def save(self, offer: Offer) -> Offer:
        """
        Persiste une offre (INSERT si nouvelle, UPDATE si existante).

        Stratégie upsert :
        1. Cherche l'offre en base par son id.
        2. Si trouvée → met à jour le modèle existant via _update_model().
        3. Sinon → crée un nouveau modèle via _entity_to_model().
        4. merge() ou add() selon le cas.
        5. flush() pour propager les changements dans la transaction.
        """
        result = await self._session.execute(
            select(OfferModel).where(OfferModel.id == offer.id)
        )
        existing = result.scalar_one_or_none()

        if existing is not None:
            _update_model(existing, offer)
            await self._session.flush()
            logger.debug("OfferRepository.save — UPDATE id=%s", offer.id)
        else:
            new_model = _entity_to_model(offer)
            self._session.add(new_model)
            await self._session.flush()
            logger.debug("OfferRepository.save — INSERT id=%s", offer.id)

        return offer

    async def delete(self, offer_id: str) -> None:
        """
        Supprime une offre. Lève OfferNotFoundError si introuvable.
        """
        result = await self._session.execute(
            select(OfferModel).where(OfferModel.id == offer_id)
        )
        model = result.scalar_one_or_none()

        if model is None:
            raise OfferNotFoundError(offer_id)

        await self._session.delete(model)
        await self._session.flush()
        logger.debug("OfferRepository.delete — id=%s", offer_id)

    async def count(self, status: OfferStatus | None = None) -> int:
        """
        Compte le nombre d'offres, avec filtre optionnel par statut.
        Utilisé pour construire les métadonnées de pagination.
        """
        query = select(func.count()).select_from(OfferModel)

        if status is not None:
            query = query.where(OfferModel.status == status.value)

        result = await self._session.execute(query)
        return result.scalar_one()
