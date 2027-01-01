"""
Schémas Pydantic pour les requêtes et réponses HTTP de l'API offres.

Rôle de ces schémas :
- Valider et désérialiser le corps des requêtes HTTP entrantes (Request schemas).
- Sérialiser les DTOs applicatifs en JSON pour les réponses HTTP (Response schemas).
- Documenter l'API automatiquement dans Swagger/OpenAPI.

Distinction schémas Pydantic vs DTOs applicatifs :
- Les DTOs (couche application) sont des dataclasses Python sans validation.
- Les schémas Pydantic (couche présentation) valident le format HTTP,
  appliquent des contraintes (longueur min/max, regex, valeurs autorisées)
  et génèrent la documentation OpenAPI.

Ces deux couches sont distinctes pour respecter l'isolation architecturale :
l'application ne dépend pas de Pydantic, la présentation ne contient
pas de logique métier.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ── Schémas de requête (Request) ──────────────────────────────────────────────


class GenerateOfferRequest(BaseModel):
    """
    Corps de la requête POST /api/v1/offers.
    Données saisies par le commerçant dans le formulaire de création.
    """

    business_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Nom de la boutique du commerçant.",
        examples=["Pizza House"],
    )
    category: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Catégorie d'activité.",
        examples=["Pizzeria"],
    )
    city: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Ville où se trouve la boutique.",
        examples=["Tunis"],
    )
    description: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Description promotionnelle en langage naturel.",
        examples=["Pizza thon, 2 achetées 1 offerte ce week-end seulement."],
    )

    @field_validator("business_name", "category", "city", "description", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Supprime les espaces en début/fin de chaque champ texte."""
        return v.strip() if isinstance(v, str) else v


class UpdateOfferRequest(BaseModel):
    """
    Corps de la requête PATCH /api/v1/offers/{id}.
    Tous les champs sont optionnels — patch partiel.
    Le commerçant peut modifier uniquement les champs qu'il souhaite corriger.
    """

    title: Optional[str] = Field(
        None, min_length=1, max_length=200, description="Titre de l'offre."
    )
    products: Optional[list[str]] = Field(
        None, description="Liste des produits concernés."
    )
    price: Optional[float] = Field(
        None, ge=0, description="Prix en TND. Doit être positif ou nul."
    )
    discount: Optional[str] = Field(
        None, max_length=200, description="Description de la réduction."
    )
    start_date: Optional[date] = Field(
        None, description="Date de début de validité (YYYY-MM-DD)."
    )
    end_date: Optional[date] = Field(
        None, description="Date de fin de validité (YYYY-MM-DD)."
    )
    conditions: Optional[list[str]] = Field(
        None, description="Conditions d'utilisation de l'offre."
    )
    publication_fr: Optional[str] = Field(
        None, min_length=1, description="Texte de publication en français."
    )
    publication_ar: Optional[str] = Field(
        None, min_length=1, description="Texte de publication en arabe."
    )
    publication_derja: Optional[str] = Field(
        None, min_length=1, description="Texte de publication en Derja tunisien."
    )

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def parse_date(cls, v: str | date | None) -> date | None:
        """Accepte une date sous forme de string ISO 8601 ou d'objet date."""
        if v is None or isinstance(v, date):
            return v
        return date.fromisoformat(str(v))


# ── Schémas de réponse (Response) ─────────────────────────────────────────────


class GeneratedOfferResponse(BaseModel):
    """Offre structurée dans la réponse JSON."""

    title: str
    products: list[str]
    price: Optional[float]
    discount: Optional[str]
    start_date: Optional[str]
    end_date: Optional[str]
    conditions: list[str]

    model_config = {"from_attributes": True}


class PublicationsResponse(BaseModel):
    """Publications multilingues dans la réponse JSON."""

    fr: str
    ar: str
    derja: str

    model_config = {"from_attributes": True}


class BusinessInfoResponse(BaseModel):
    """Informations boutique dans la réponse JSON."""

    business_name: str
    category: str
    city: str

    model_config = {"from_attributes": True}


class OfferHistoryEntryResponse(BaseModel):
    """Entrée d'historique dans la réponse JSON."""

    label: str
    date: str

    model_config = {"from_attributes": True}


class OfferRecordResponse(BaseModel):
    """
    Réponse complète représentant une offre avec toutes ses métadonnées.

    C'est le schéma retourné par tous les endpoints de l'API.
    Il correspond exactement au type TypeScript OfferRecord du frontend.
    """

    id: str
    business: BusinessInfoResponse
    offer: GeneratedOfferResponse
    publications: PublicationsResponse
    missing_fields: list[str]
    warnings: list[str]
    status: str
    created_at: str
    updated_at: str
    history: list[OfferHistoryEntryResponse]

    model_config = {"from_attributes": True}


class OffersListResponse(BaseModel):
    """Réponse paginée pour la liste des offres."""

    items: list[OfferRecordResponse]
    total: int
    limit: int
    offset: int
    has_more: bool

    model_config = {"from_attributes": True}


class ErrorResponse(BaseModel):
    """Format uniforme de toutes les réponses d'erreur."""

    error: str = Field(description="Code d'erreur machine-readable.")
    detail: str = Field(description="Message lisible par l'utilisateur.")


# ── Convertisseurs DTO → Schema ────────────────────────────────────────────────


def offer_dto_to_response(dto) -> OfferRecordResponse:
    """
    Convertit un OfferRecordOutputDTO en OfferRecordResponse Pydantic.

    Fait le pont entre la couche application (dataclasses) et
    la couche présentation (Pydantic models).
    """
    return OfferRecordResponse(
        id=dto.id,
        business=BusinessInfoResponse(
            business_name=dto.business.business_name,
            category=dto.business.category,
            city=dto.business.city,
        ),
        offer=GeneratedOfferResponse(
            title=dto.offer.title,
            products=dto.offer.products,
            price=dto.offer.price,
            discount=dto.offer.discount,
            start_date=dto.offer.start_date,
            end_date=dto.offer.end_date,
            conditions=dto.offer.conditions,
        ),
        publications=PublicationsResponse(
            fr=dto.publications.fr,
            ar=dto.publications.ar,
            derja=dto.publications.derja,
        ),
        missing_fields=dto.missing_fields,
        warnings=dto.warnings,
        status=dto.status,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
        history=[
            OfferHistoryEntryResponse(label=h.label, date=h.date)
            for h in dto.history
        ],
    )


def offers_list_dto_to_response(dto) -> OffersListResponse:
    """Convertit un OffersListOutputDTO en OffersListResponse Pydantic."""
    return OffersListResponse(
        items=[offer_dto_to_response(item) for item in dto.items],
        total=dto.total,
        limit=dto.limit,
        offset=dto.offset,
        has_more=dto.has_more,
    )
