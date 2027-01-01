"""
Énumération des statuts possibles d'une offre.

Un statut représente l'étape de l'offre dans son cycle de vie :

    draft  →  pending_review  →  approved

Règles métier importantes :
- Une offre générée par l'IA démarre toujours en pending_review.
- Seul le commerçant peut déclencher la transition vers approved.
- Une offre approved repasse à pending_review si elle est modifiée.
- Aucune transition automatique vers approved n'est permise.
"""

from enum import Enum


class OfferStatus(str, Enum):
    """
    Statut du cycle de vie d'une offre.

    Hérite de str pour que la valeur soit sérialisable directement
    en JSON sans conversion supplémentaire.
    Exemple : OfferStatus.DRAFT == "draft" → True
    """

    DRAFT = "draft"
    """
    Brouillon — offre incomplète ou non soumise à la génération IA.
    Utilisé quand le commerçant commence à remplir le formulaire
    sans terminer le processus de génération.
    """

    PENDING_REVIEW = "pending_review"
    """
    En attente de validation — offre générée par l'IA, visible par
    le commerçant mais pas encore approuvée.
    C'est le statut initial de toute offre issue de la génération IA.
    """

    APPROVED = "approved"
    """
    Validée — le commerçant a explicitement approuvé l'offre.
    Cette validation ne signifie pas publication externe sur ByMap.
    C'est un acte délibéré du commerçant, jamais automatique.
    """

    @property
    def label_fr(self) -> str:
        """Libellé français pour l'affichage dans l'interface."""
        labels = {
            OfferStatus.DRAFT: "Brouillon",
            OfferStatus.PENDING_REVIEW: "À valider",
            OfferStatus.APPROVED: "Validée",
        }
        return labels[self]

    def can_transition_to(self, target: "OfferStatus") -> bool:
        """
        Vérifie si la transition vers le statut cible est autorisée.

        Transitions valides :
        - draft          → pending_review  (après génération IA)
        - pending_review → approved        (après validation commerçant)
        - approved       → pending_review  (après modification)

        Transitions interdites :
        - draft          → approved        (doit passer par pending_review)
        - approved       → draft           (une offre approuvée ne régresse pas)
        """
        allowed: dict["OfferStatus", set["OfferStatus"]] = {
            OfferStatus.DRAFT: {OfferStatus.PENDING_REVIEW},
            OfferStatus.PENDING_REVIEW: {OfferStatus.APPROVED},
            OfferStatus.APPROVED: {OfferStatus.PENDING_REVIEW},
        }
        return target in allowed.get(self, set())
