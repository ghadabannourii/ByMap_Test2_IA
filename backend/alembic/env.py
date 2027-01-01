"""
Configuration Alembic pour les migrations asynchrones.

Modifications par rapport au template par défaut :
1. L'URL de base de données est lue depuis app.core.config.settings
   (respecte les variables d'environnement, pas de valeur hardcodée).
2. On utilise AsyncEngine (run_async_migrations) car notre stack est async.
3. Base.metadata est importé pour que Alembic détecte automatiquement
   les tables lors des migrations autogénérées (--autogenerate).

Deux modes de migration Alembic :
- offline : génère le SQL sans connexion (utile en CI/CD).
- online  : applique les migrations directement sur la base.
"""

import asyncio
import sys
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ── Import de notre configuration et de nos modèles ──────────────────────────
# L'import des modèles est OBLIGATOIRE pour que Base.metadata les connaisse.
# Sans cet import, Alembic ne détecte aucune table à créer.

from app.core.config import settings
from app.infrastructure.database.base import Base
import app.infrastructure.database.models.offer_model  # noqa: F401 — enregistre OfferModel

# ── Configuration Alembic ─────────────────────────────────────────────────────
config = context.config

# Configure le logging depuis alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Schéma cible pour --autogenerate
target_metadata = Base.metadata

# Surcharge de l'URL depuis nos Settings (priorité sur alembic.ini)
config.set_main_option("sqlalchemy.url", settings.database_url)


# ── Mode offline ──────────────────────────────────────────────────────────────


def run_migrations_offline() -> None:
    """
    Exécute les migrations en mode offline (sans connexion active).
    Génère les instructions SQL dans stdout ou un fichier.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# ── Mode online async ─────────────────────────────────────────────────────────


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Crée l'engine async et applique les migrations."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # pas de pool pour les migrations
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    """
    Point d'entrée pour le mode online — lance la coroutine async.

    Sur Windows, Python utilise ProactorEventLoop par défaut (Python 3.8+).
    psycopg v3 async requiert SelectorEventLoop.
    On force SelectorEventLoop uniquement sur Windows pour la compatibilité.
    """
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )
    asyncio.run(run_async_migrations())


# ── Dispatch ──────────────────────────────────────────────────────────────────

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
