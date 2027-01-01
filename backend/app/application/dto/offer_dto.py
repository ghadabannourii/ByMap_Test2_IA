"""
DTOs (Data Transfer Objects) de la couche application.

Un DTO est un objet dont le seul rôle est de transporter des données
entre les couches de l'architecture. Il n'a pas de comportement métier.

Pourquoi des DTOs et pas les entités domaine directement ?
- Découplage : la présentation ne dépend pas de la structure interne
  des entités. On peut changer l'entité sans casser l'API.
- Contrôle : on choisit exactement quels champs exposer ou accepter.
- Sécurité : on évite d'exposer des champs internes non voulus.

On utilise ici des dataclasses Python standard (pas Pydantic) car ces
DTOs vivent dans la couche application, qui doit rester indépendante
de Pydantic. La validation Pydantic se fait dans la couche présentation
(schemas/), pas ici.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


# ── DTOs d'entrée (Input DTOs) ────────────────────────────────────────────────


@dataclass(frozen=True)
class GenerateOfferInputDTO:
    """
    Données envoyées par le commerçant pour déclencher la génération IA.

    Correspond exactement au formulaire de création d'offre du frontend :
        OfferGenerationInput { business_name, category, city, description }
    """

    business_name: str
    category: str
    city: str
    description: str


@dataclass(frozen=True)
class UpdateOfferInputDTO:
    """
    Données envoyées par le commerçant lors de la modification d'une offre.

    Le commerçant peut modifier les champs structurés ET les publications.
    Tous les champs sont optionnels : seuls les champs fournis sont mis à jour.
    """

    # Champs de l'offre structurée
    title: Optional[str] = None
    products: Optional[list[str]] = None
    price: Optional[float] = None
    discount: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    conditions: Optional[list[str]] = None

    # Publications multilingues
    publication_fr: Optional[str] = None
    publication_ar: Optional[str] = None
    publication_derja: Optional[str] = None


# ── DTOs de sortie (Output DTOs) ──────────────────────────────────────────────


@dataclass(frozen=True)
class GeneratedOfferDTO:
    """
    Représentation sérialisable d'une offre structurée générée par l'IA.
    Miroir de l'entité GeneratedOffer, sans comportement métier.
    """

    title: str
    products: list[str]
    price: Optional[float]
    discount: Optional[str]
    start_date: Optional[str]   # ISO 8601 : "2027-02-01"
    end_date: Optional[str]     # ISO 8601 : "2027-02-28"
    conditions: list[str]


@dataclass(frozen=True)
class PublicationsDTO:
    """
    Publications multilingues sérialisables.
    Miroir de l'entité Publications.
    """

    fr: str
    ar: str
    derja: str


@dataclass(frozen=True)
class OfferHistoryEntryDTO:
    """Entrée d'historique sérialisable."""

    label: str
    date: str   # ISO 8601


@dataclass(frozen=True)
class BusinessInfoDTO:
    """Informations boutique sérialisables."""

    business_name: str
    category: str
    city: str


@dataclass(frozen=True)
class OfferRecordOutputDTO:
    """
    DTO de sortie complet représentant une offre avec toutes ses métadonnées.

    C'est ce que retournent tous les use cases — jamais l'entité Offer brute.
    Le frontend reçoit exactement cette structure via l'API.

    Correspond à l'interface TypeScript du frontend :
        OfferRecord { id, business, offer, publications,
                      missing_fields, warnings, status,
                      created_at, updated_at, history }
    """

    id: str
    business: BusinessInfoDTO
    offer: GeneratedOfferDTO
    publications: PublicationsDTO
    missing_fields: list[str]
    warnings: list[str]
    status: str                         # valeur string de OfferStatus
    created_at: str                     # ISO 8601
    updated_at: str                     # ISO 8601
    history: list[OfferHistoryEntryDTO] = field(default_factory=list)


@dataclass(frozen=True)
class OffersListOutputDTO:
    """
    DTO de sortie pour la liste paginée des offres.
    Contient les métadonnées de pagination en plus des offres.
    """

    items: list[OfferRecordOutputDTO]
    total: int
    limit: int
    offset: int

    @property
    def has_more(self) -> bool:
        """Vrai s'il existe des offres au-delà de cette page."""
        return self.offset + self.limit < self.total
