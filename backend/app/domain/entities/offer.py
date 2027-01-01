"""
Entités du domaine offre.

Une entité (entity) est un objet métier qui a une identité propre
et un cycle de vie. Elle encapsule les données ET les règles qui
s'appliquent à ces données.

RÈGLE FONDAMENTALE : ce fichier n'importe rien de FastAPI, SQLAlchemy,
Pydantic ou de toute autre bibliothèque externe. Il n'utilise que
la bibliothèque standard Python.

Hiérarchie :
    BusinessInfo          — informations sur la boutique du commerçant
    GeneratedOffer        — champs structurés extraits de la description
    Publications          — textes publicitaires dans les trois langues
    OfferHistoryEntry     — trace d'une action sur l'offre
    Offer                 — entité principale, agrège tout ce qui précède
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from app.domain.enums.offer_status import OfferStatus


# ── Objets valeurs (Value Objects) ────────────────────────────────────────────
# Un objet valeur n'a pas d'identité propre : deux instances avec les mêmes
# données sont considérées égales. On les représente avec @dataclass(frozen=True).


@dataclass(frozen=True)
class BusinessInfo:
    """
    Informations sur la boutique du commerçant.

    Ces données alimentent la génération IA et apparaissent
    dans les publications.
    """

    business_name: str
    category: str
    city: str

    def __post_init__(self) -> None:
        if not self.business_name.strip():
            raise ValueError("Le nom de la boutique ne peut pas être vide.")
        if not self.category.strip():
            raise ValueError("La catégorie ne peut pas être vide.")
        if not self.city.strip():
            raise ValueError("La ville ne peut pas être vide.")


@dataclass(frozen=True)
class GeneratedOffer:
    """
    Offre structurée extraite de la description du commerçant par l'IA.

    Chaque champ peut être None si l'information n'a pas été fournie.
    L'IA ne doit JAMAIS inventer un prix, une date ou un produit absent
    de la description originale.
    """

    title: str
    products: tuple[str, ...]
    price: float | None
    discount: str | None
    start_date: date | None
    end_date: date | None
    conditions: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Le titre de l'offre ne peut pas être vide.")
        if self.price is not None and self.price < 0:
            raise ValueError("Le prix doit être positif ou nul.")
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError(
                "La date de fin doit être postérieure ou égale à la date de début."
            )

    @property
    def missing_fields(self) -> list[str]:
        """
        Retourne la liste des champs non renseignés.

        Ces champs sont signalés au commerçant comme informations
        à compléter avant toute approbation.
        """
        missing = []
        if not self.products:
            missing.append("produits")
        if self.price is None:
            missing.append("prix")
        if self.start_date is None:
            missing.append("date_debut")
        if self.end_date is None:
            missing.append("date_fin")
        if not self.conditions:
            missing.append("conditions")
        return missing

    @property
    def is_complete(self) -> bool:
        """Vrai si aucun champ obligatoire n'est manquant."""
        return len(self.missing_fields) == 0


@dataclass(frozen=True)
class Publications:
    """
    Publications promotionnelles dans les trois langues cibles.

    fr    — texte en français standard
    ar    — texte en arabe (RTL, compatible Unicode)
    derja — texte en dialecte tunisien (Derja)

    Les trois textes doivent rester cohérents avec le GeneratedOffer
    associé. La cohérence est vérifiée par les guardrails (Phase 6).
    """

    fr: str
    ar: str
    derja: str

    def __post_init__(self) -> None:
        for lang, text in (("fr", self.fr), ("ar", self.ar), ("derja", self.derja)):
            if not text.strip():
                raise ValueError(f"La publication '{lang}' ne peut pas être vide.")

    @property
    def all_texts(self) -> dict[str, str]:
        """Retourne les trois publications sous forme de dictionnaire."""
        return {"fr": self.fr, "ar": self.ar, "derja": self.derja}


@dataclass(frozen=True)
class OfferHistoryEntry:
    """
    Entrée dans l'historique d'une offre.

    Chaque action significative (génération, modification, approbation)
    est tracée avec un libellé et un horodatage UTC.
    """

    label: str
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "date": self.timestamp.isoformat(),
        }


# ── Entité principale ─────────────────────────────────────────────────────────


@dataclass
class Offer:
    """
    Entité principale du domaine.

    Agrège toutes les informations d'une offre promotionnelle :
    les données de la boutique, l'offre structurée générée par l'IA,
    les publications multilingues, les avertissements et l'historique.

    Responsabilités :
    - Maintenir l'invariant : une offre approved ne peut être modifiée
      sans repasser en pending_review.
    - Exposer les règles d'approbation (can_approve).
    - Tracer chaque changement d'état dans l'historique.

    Utilise @dataclass (non frozen) car l'entité évolue dans le temps.
    L'identité est portée par `id`, pas par les valeurs des champs.
    """

    id: str
    business: BusinessInfo
    offer: GeneratedOffer
    publications: Publications
    status: OfferStatus
    warnings: list[str]
    created_at: datetime
    updated_at: datetime
    history: list[OfferHistoryEntry] = field(default_factory=list)

    # ── Règles d'approbation ──────────────────────────────────────────────────

    @property
    def can_approve(self) -> bool:
        """
        Vrai si l'offre satisfait toutes les conditions d'approbation :
        1. Statut pending_review (pas draft, pas déjà approved).
        2. Tous les champs obligatoires sont renseignés.
        3. Aucun avertissement actif.

        Le commerçant doit corriger les avertissements avant d'approuver.
        """
        return (
            self.status == OfferStatus.PENDING_REVIEW
            and self.offer.is_complete
            and len(self.warnings) == 0
        )

    # ── Transitions d'état ────────────────────────────────────────────────────

    def approve(self) -> None:
        """
        Transition vers le statut APPROVED.

        Lève une exception domaine si les conditions ne sont pas remplies.
        L'appelant (use case) capturera cette exception.
        """
        from app.domain.exceptions.offer_exceptions import (
            CannotApproveOfferError,
        )

        if not self.can_approve:
            reasons: list[str] = []
            if self.status != OfferStatus.PENDING_REVIEW:
                reasons.append(f"statut actuel : {self.status.value}")
            if not self.offer.is_complete:
                reasons.append(
                    f"champs manquants : {', '.join(self.offer.missing_fields)}"
                )
            if self.warnings:
                reasons.append(f"{len(self.warnings)} avertissement(s) actif(s)")
            raise CannotApproveOfferError(self.id, reasons)

        self.status = OfferStatus.APPROVED
        self.updated_at = datetime.now(tz=timezone.utc)
        self.history.append(OfferHistoryEntry("Offre validée par le commerçant"))

    def update_content(
        self,
        offer: GeneratedOffer,
        publications: Publications,
        warnings: list[str],
    ) -> None:
        """
        Met à jour le contenu de l'offre après modification par le commerçant.

        Règle métier : toute modification d'une offre approuvée la repasse
        automatiquement en pending_review — le commerçant doit re-valider.
        """
        self.offer = offer
        self.publications = publications
        self.warnings = warnings
        self.updated_at = datetime.now(tz=timezone.utc)

        if self.status == OfferStatus.APPROVED:
            self.status = OfferStatus.PENDING_REVIEW
            self.history.append(
                OfferHistoryEntry(
                    "Offre repassée en attente de validation après modification"
                )
            )
        else:
            self.history.append(OfferHistoryEntry("Offre modifiée"))

    # ── Détection des avertissements ──────────────────────────────────────────

    @staticmethod
    def detect_warnings(offer: GeneratedOffer, description: str) -> list[str]:
        """
        Détecte les promesses potentiellement trompeuses dans l'offre.

        Règles appliquées :
        1. Superlatifs absolus sans preuve (meilleur, imbattable, garanti...).
        2. "Gratuit" ou "offert" quand un achat est requis.
        3. Contradictions de dates.
        4. Prix négatif ou invalide.

        Cette méthode est une règle DOMAINE : elle appartient ici, pas dans
        un service applicatif, car elle encode une politique métier de ByMap.
        """
        warnings: list[str] = []
        full_text = f"{offer.title} {description} {' '.join(offer.conditions)}"

        # Superlatifs absolus
        if re.search(
            r"\b(meilleur|imbattable|garanti[tes]*|100\s*%|n°\s*1|leader)\b",
            full_text,
            re.IGNORECASE,
        ):
            warnings.append(
                "Cette offre contient une promesse absolue. "
                "Vérifiez que vous pouvez la justifier avant de la publier."
            )

        # "Gratuit" avec achat requis
        if re.search(r"\bgratuie?[st]?\w*\b", full_text, re.IGNORECASE) and re.search(
            r"\bachet\w+|\bcommand\w+|\bpour\b", full_text, re.IGNORECASE
        ):
            warnings.append(
                "L'offre mentionne 'gratuit' mais semble nécessiter un achat. "
                "Précisez les conditions pour éviter toute ambiguïté."
            )

        # Contradiction de dates
        if (
            offer.start_date is not None
            and offer.end_date is not None
            and offer.end_date < offer.start_date
        ):
            warnings.append(
                "La date de fin est antérieure à la date de début. "
                "Vérifiez les dates de validité de l'offre."
            )

        return warnings

    # ── Représentation ────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"Offer(id={self.id!r}, status={self.status.value!r}, "
            f"title={self.offer.title!r})"
        )
