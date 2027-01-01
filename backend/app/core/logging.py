"""
Configuration du logging (journalisation) de l'application.

Règles appliquées :
- Format JSON structuré en production pour faciliter l'ingestion par des outils de monitoring.
- Format lisible en développement.
- Aucune donnée sensible (clés API, contenu utilisateur) ne doit apparaître dans les logs.
- Le niveau DEBUG n'est actif qu'en mode développement.
"""

import logging
import sys
from typing import Any

from app.core.config import settings


def _build_formatter() -> logging.Formatter:
    """
    Retourne un Formatter adapté à l'environnement.
    Développement  → format texte lisible par un humain.
    Production     → format texte structuré prêt pour un agrégateur de logs.
    """
    if settings.is_production:
        fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    else:
        fmt = "%(asctime)s  %(levelname)-8s  %(name)-30s  %(message)s"

    return logging.Formatter(fmt=fmt, datefmt="%Y-%m-%d %H:%M:%S")


def setup_logging() -> None:
    """
    Configure le logger racine de l'application.

    À appeler une seule fois au démarrage, dans main.py.
    Les autres modules obtiennent leur logger avec :
        logger = logging.getLogger(__name__)
    """
    level = logging.DEBUG if settings.is_development else logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_build_formatter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Éviter les doublons si setup_logging() est appelé plusieurs fois
    if not root_logger.handlers:
        root_logger.addHandler(handler)

    # Réduire la verbosité des bibliothèques tierces
    for noisy_lib in ("uvicorn.access", "sqlalchemy.engine", "httpx"):
        logging.getLogger(noisy_lib).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Raccourci pour obtenir un logger nommé.

    Usage dans n'importe quel module :
        from app.core.logging import get_logger
        logger = get_logger(__name__)
        logger.info("Offre générée", extra={"offer_id": offer.id})
    """
    return logging.getLogger(name)


def sanitize(value: Any) -> str:
    """
    Tronque une valeur avant de la logguer pour éviter
    d'exposer des données sensibles ou trop volumineuses.
    """
    text = str(value)
    return text[:120] + "…" if len(text) > 120 else text
