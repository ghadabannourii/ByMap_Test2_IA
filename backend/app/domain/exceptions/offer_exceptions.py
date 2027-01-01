"""
Exceptions spécifiques au domaine offre.

Ces exceptions représentent des violations de règles métier propres
aux offres promotionnelles. Elles héritent des exceptions de base
définies dans core/exceptions.py.

Principe : chaque exception porte suffisamment d'information pour
que la couche présentation puisse construire un message d'erreur
utile sans connaître les détails internes du domaine.
"""

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError,
)


class OfferNotFoundError(NotFoundError):
    """
    Aucune offre ne correspond à l'identifiant fourni.

    Levée par le repository quand un GET ou une mutation cible
    un identifiant inexistant en base.

    Usage :
        raise OfferNotFoundError("offre-123")
    """

    def __init__(self, offer_id: str) -> None:
        self.offer_id = offer_id
        super().__init__(resource="Offre", identifier=offer_id)


class CannotApproveOfferError(ConflictError):
    """
    L'offre ne satisfait pas les conditions requises pour être approuvée.

    Raisons possibles :
    - Statut incorrect (déjà approved, ou encore draft).
    - Champs obligatoires manquants (prix, dates, produits...).
    - Avertissements actifs non résolus.

    Le champ `reasons` liste les obstacles spécifiques pour aider
    le commerçant à comprendre ce qu'il doit corriger.

    Usage :
        raise CannotApproveOfferError(
            "offre-123",
            ["champs manquants : prix, date_fin", "1 avertissement actif"]
        )
    """

    def __init__(self, offer_id: str, reasons: list[str]) -> None:
        self.offer_id = offer_id
        self.reasons = reasons
        reasons_text = " | ".join(reasons) if reasons else "conditions non remplies"
        super().__init__(
            f"Impossible de valider l'offre '{offer_id}' : {reasons_text}"
        )


class OfferAlreadyApprovedError(ConflictError):
    """
    Tentative d'approuver une offre qui est déjà dans le statut approved.

    Levée quand le commerçant clique sur "Valider" une seconde fois
    sans avoir modifié l'offre entre-temps.

    Usage :
        raise OfferAlreadyApprovedError("offre-123")
    """

    def __init__(self, offer_id: str) -> None:
        self.offer_id = offer_id
        super().__init__(
            f"L'offre '{offer_id}' est déjà validée. "
            "Modifiez-la avant de la soumettre à nouveau."
        )


class InvalidOfferDescriptionError(ValidationError):
    """
    La description fournie par le commerçant ne permet pas de générer
    une offre valide.

    Exemples :
    - Description vide ou composée uniquement d'espaces.
    - Description trop courte pour extraire des informations utiles.

    Usage :
        raise InvalidOfferDescriptionError(
            "La description est trop courte pour générer une offre."
        )
    """

    def __init__(self, reason: str) -> None:
        super().__init__(
            message=f"Description invalide : {reason}",
            field="description",
        )


class InvalidOfferFieldError(ValidationError):
    """
    Un champ spécifique de l'offre structurée enfreint une règle métier.

    Distinct de InvalidOfferDescriptionError : ici l'erreur porte sur
    un champ précis de l'offre après génération ou lors d'une modification.

    Usage :
        raise InvalidOfferFieldError("end_date", "doit être après la date de début")
    """

    def __init__(self, field_name: str, reason: str) -> None:
        super().__init__(
            message=f"Champ '{field_name}' invalide : {reason}",
            field=field_name,
        )
