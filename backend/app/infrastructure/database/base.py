"""
Base déclarative SQLAlchemy.

Ce fichier définit la classe Base dont héritent tous les modèles SQLAlchemy.
Centraliser la Base ici permet à Alembic de découvrir automatiquement
tous les modèles lors de la génération des migrations.

Usage dans un modèle :
    from app.infrastructure.database.base import Base

    class OfferModel(Base):
        __tablename__ = "offers"
        ...

Usage dans Alembic (alembic/env.py) :
    from app.infrastructure.database.base import Base
    target_metadata = Base.metadata
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Classe de base pour tous les modèles SQLAlchemy de l'application.

    DeclarativeBase (SQLAlchemy 2.x) remplace l'ancienne syntaxe
    declarative_base(). Elle fournit :
    - Base.metadata : registre de toutes les tables définies
    - Base.registry  : mappage classes ↔ tables
    """
    pass
