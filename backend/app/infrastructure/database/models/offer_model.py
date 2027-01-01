"""
Modèle SQLAlchemy pour la table `offers`.

Ce fichier représente le schéma de la base de données.
Il est DISTINCT de l'entité domaine Offer.

Pourquoi deux objets séparés (modèle + entité) ?
- Le modèle est un reflet de la table SQL : colonnes, types, index.
- L'entité encode les règles métier : transitions d'état, approbation.
- Changer le schéma SQL ne casse pas les règles métier, et vice-versa.
- Le repository fait la traduction entre les deux.

Stratégie de stockage des données complexes :
- products, conditions, warnings, history → type JSON SQLAlchemy (sa.JSON)
  - Sur SQLite  : stocké comme TEXT, SQLAlchemy sérialise/désérialise automatiquement
  - Sur PostgreSQL : stocké comme JSON natif
  - Si JSONB PostgreSQL est nécessaire pour les performances (indexation, requêtes
    jsonpath), utiliser explicitement postgresql.JSONB — pas fait ici car hors scope.
- price      → REAL (float)
- dates      → TEXT au format ISO 8601 ("2027-02-01")
- timestamps → TEXT ISO 8601 avec timezone UTC
"""

from __future__ import annotations

from sqlalchemy import Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class OfferModel(Base):
    """
    Représentation SQL d'une offre promotionnelle.

    Une ligne = une offre complète avec toutes ses métadonnées.
    Les données structurées (products, history...) sont sérialisées en JSON.

    Mapped[str] et mapped_column() : syntaxe SQLAlchemy 2.x typée.
    Elle remplace l'ancienne syntaxe Column(String) et apporte
    la vérification de types à la compilation.
    """

    __tablename__ = "offers"

    # ── Identifiant ───────────────────────────────────────────────────────────
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    """Identifiant unique généré par le use case (ex: 'offre-abc123def456')."""

    # ── Informations boutique ─────────────────────────────────────────────────
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    business_category: Mapped[str] = mapped_column(String(100), nullable=False)
    business_city: Mapped[str] = mapped_column(String(100), nullable=False)

    # ── Offre structurée ──────────────────────────────────────────────────────
    offer_title: Mapped[str] = mapped_column(String(200), nullable=False)
    offer_products: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    """JSON array : ["Pizza thon", "Pizza 4 fromages"]"""
    offer_price: Mapped[float | None] = mapped_column(nullable=True)
    offer_discount: Mapped[str | None] = mapped_column(String(200), nullable=True)
    offer_start_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    """ISO 8601 date : "2027-02-01" ou NULL"""
    offer_end_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    offer_conditions: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    """JSON array : ["Sur présentation du flyer"]"""

    # ── Publications multilingues ─────────────────────────────────────────────
    publication_fr: Mapped[str] = mapped_column(Text, nullable=False)
    publication_ar: Mapped[str] = mapped_column(Text, nullable=False)
    publication_derja: Mapped[str] = mapped_column(Text, nullable=False)

    # ── Guardrails ────────────────────────────────────────────────────────────
    warnings: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    """JSON array de messages d'avertissement."""

    # ── Statut ────────────────────────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending_review"
    )
    """Valeur string de OfferStatus : 'draft' | 'pending_review' | 'approved'."""

    # ── Historique ────────────────────────────────────────────────────────────
    history: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    """JSON array : [{"label": "Offre générée", "date": "2027-01-01T..."}]"""

    # ── Timestamps ────────────────────────────────────────────────────────────
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    """ISO 8601 datetime UTC : "2027-01-01T12:00:00+00:00"."""
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)

    # ── Index pour les requêtes fréquentes ────────────────────────────────────
    __table_args__ = (
        Index("ix_offers_status", "status"),
        Index("ix_offers_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"OfferModel(id={self.id!r}, status={self.status!r}, "
            f"title={self.offer_title!r})"
        )
