"""use_json_type_for_array_columns

Revision ID: bf04d6c51fa3
Revises: a1b903e50ba1
Create Date: 2027-01-01 23:03:45.147038

PostgreSQL ne peut pas convertir TEXT → JSON automatiquement.
Il faut utiliser la clause USING col::json qui indique à PostgreSQL
d'interpréter la valeur TEXT existante comme du JSON.
Les colonnes contiennent déjà du JSON valide (sérialisé par le repository),
donc le cast est sûr.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bf04d6c51fa3'
down_revision: Union[str, Sequence[str], None] = 'a1b903e50ba1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Colonnes à convertir TEXT → JSON
_JSON_COLUMNS = ["offer_products", "offer_conditions", "warnings", "history"]


def upgrade() -> None:
    """
    Convertit les colonnes JSON-en-TEXT vers le type JSON natif PostgreSQL.

    La clause postgresql_using='col::json' est obligatoire pour PostgreSQL :
    il ne peut pas inférer automatiquement qu'un TEXT contient du JSON valide.
    Sur SQLite ce cast n'est pas nécessaire (TEXT et JSON sont équivalents).
    """
    for col in _JSON_COLUMNS:
        op.alter_column(
            "offers",
            col,
            existing_type=sa.TEXT(),
            type_=sa.JSON(),
            existing_nullable=False,
            postgresql_using=f"{col}::json",
        )


def downgrade() -> None:
    """Repasse les colonnes JSON → TEXT (cast implicite possible dans ce sens)."""
    for col in reversed(_JSON_COLUMNS):
        op.alter_column(
            "offers",
            col,
            existing_type=sa.JSON(),
            type_=sa.TEXT(),
            existing_nullable=False,
        )
