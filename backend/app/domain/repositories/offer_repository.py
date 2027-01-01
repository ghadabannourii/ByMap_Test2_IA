"""
Interface abstraite du repository d'offres.

Un repository (dépôt) est l'abstraction qui sépare le domaine
de la persistance. Le domaine déclare ICI ce dont il a besoin
(les opérations), sans savoir comment elles sont implémentées.

La couche infrastructure fournira l'implémentation concrète
(SQLAlchemy + SQLite). La couche application dépend uniquement
de cette interface — jamais de l'implémentation concrète.

Ce principe s'appelle l'Inversion de Dépendance (le D de SOLID) :
les couches de haut niveau (domaine, application) ne dépendent pas
des couches de bas niveau (infrastructure). Les deux dépendent
d'abstractions.

Toutes les méthodes sont async car la base de données sera
accédée de façon asynchrone (aiosqlite).
"""

from abc import ABC, abstractmethod

from app.domain.entities.offer import Offer
from app.domain.enums.offer_status import OfferStatus


class IOfferRepository(ABC):
    """
    Interface abstraite définissant le contrat de persistance des offres.

    Toute classe qui hérite de IOfferRepository DOIT implémenter
    toutes les méthodes marquées @abstractmethod, sinon Python
    lèvera une TypeError à l'instanciation.

    Nomenclature :
    - get_*   → lectures, ne modifient pas l'état
    - save    → création ou mise à jour (upsert)
    - delete  → suppression

    Les méthodes ne lèvent pas d'exceptions de base de données :
    elles lèvent des exceptions domaine (OfferNotFoundError, etc.)
    que la couche application sait gérer.
    """

    @abstractmethod
    async def get_by_id(self, offer_id: str) -> Offer:
        """
        Récupère une offre par son identifiant unique.

        Lève OfferNotFoundError si aucune offre ne correspond.

        Args:
            offer_id: Identifiant unique de l'offre.

        Returns:
            L'entité Offer correspondante.

        Raises:
            OfferNotFoundError: Si l'offre n'existe pas.
        """
        ...

    @abstractmethod
    async def get_all(
        self,
        status: OfferStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Offer]:
        """
        Récupère la liste des offres avec filtrage et pagination optionnels.

        Args:
            status: Filtre par statut. None = toutes les offres.
            limit:  Nombre maximum d'offres à retourner (défaut : 50).
            offset: Nombre d'offres à ignorer depuis le début (pagination).

        Returns:
            Liste d'entités Offer, triées par date de création décroissante.
        """
        ...

    @abstractmethod
    async def save(self, offer: Offer) -> Offer:
        """
        Persiste une offre (création ou mise à jour).

        Si une offre avec le même id existe déjà, elle est mise à jour.
        Sinon, elle est créée.

        Args:
            offer: L'entité Offer à persister.

        Returns:
            L'entité Offer telle qu'elle est en base après la sauvegarde
            (peut inclure des champs calculés par la base, ex: timestamps).
        """
        ...

    @abstractmethod
    async def delete(self, offer_id: str) -> None:
        """
        Supprime une offre par son identifiant.

        Args:
            offer_id: Identifiant unique de l'offre à supprimer.

        Raises:
            OfferNotFoundError: Si l'offre n'existe pas.
        """
        ...

    @abstractmethod
    async def count(self, status: OfferStatus | None = None) -> int:
        """
        Retourne le nombre total d'offres, avec filtre optionnel par statut.

        Utilisé pour construire les métadonnées de pagination.

        Args:
            status: Filtre par statut. None = toutes les offres.

        Returns:
            Nombre d'offres correspondant au filtre.
        """
        ...
