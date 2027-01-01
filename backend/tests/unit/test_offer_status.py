"""
Tests unitaires — machine d'états OfferStatus.

Couvre :
- Valeurs de l'enum
- Sérialisation string (héritage str)
- Labels français
- Toutes les transitions valides et invalides
"""

import pytest
from app.domain.enums.offer_status import OfferStatus


class TestOfferStatusValues:
    def test_draft_value(self):
        assert OfferStatus.DRAFT == "draft"

    def test_pending_review_value(self):
        assert OfferStatus.PENDING_REVIEW == "pending_review"

    def test_approved_value(self):
        assert OfferStatus.APPROVED == "approved"

    def test_is_string_serializable(self):
        """L'enum hérite de str — sa valeur est sérialisable directement en JSON."""
        assert isinstance(OfferStatus.DRAFT, str)
        # En Python 3.11+, str() sur un StrEnum peut retourner le nom complet.
        # On vérifie la valeur via .value ou la comparaison directe.
        assert OfferStatus.PENDING_REVIEW.value == "pending_review"
        assert OfferStatus.PENDING_REVIEW == "pending_review"

    def test_from_string(self):
        """On peut reconstruire l'enum depuis sa valeur string."""
        assert OfferStatus("draft") == OfferStatus.DRAFT
        assert OfferStatus("pending_review") == OfferStatus.PENDING_REVIEW
        assert OfferStatus("approved") == OfferStatus.APPROVED

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError):
            OfferStatus("invalid_status")


class TestOfferStatusLabels:
    def test_draft_label_fr(self):
        assert OfferStatus.DRAFT.label_fr == "Brouillon"

    def test_pending_review_label_fr(self):
        assert OfferStatus.PENDING_REVIEW.label_fr == "À valider"

    def test_approved_label_fr(self):
        assert OfferStatus.APPROVED.label_fr == "Validée"


class TestOfferStatusTransitions:
    """
    Machine d'états autorisée :
        draft  →  pending_review
        pending_review  →  approved
        approved  →  pending_review

    Toutes les autres transitions sont interdites.
    """

    # ── Transitions valides ───────────────────────────────────────────────────

    def test_draft_to_pending_review_allowed(self):
        assert OfferStatus.DRAFT.can_transition_to(OfferStatus.PENDING_REVIEW) is True

    def test_pending_review_to_approved_allowed(self):
        assert OfferStatus.PENDING_REVIEW.can_transition_to(OfferStatus.APPROVED) is True

    def test_approved_to_pending_review_allowed(self):
        """Une offre approuvée peut repasser en pending_review après modification."""
        assert OfferStatus.APPROVED.can_transition_to(OfferStatus.PENDING_REVIEW) is True

    # ── Transitions interdites ────────────────────────────────────────────────

    def test_draft_to_approved_forbidden(self):
        """On ne peut pas approuver directement depuis draft."""
        assert OfferStatus.DRAFT.can_transition_to(OfferStatus.APPROVED) is False

    def test_draft_to_draft_forbidden(self):
        assert OfferStatus.DRAFT.can_transition_to(OfferStatus.DRAFT) is False

    def test_pending_review_to_draft_forbidden(self):
        assert OfferStatus.PENDING_REVIEW.can_transition_to(OfferStatus.DRAFT) is False

    def test_pending_review_to_pending_review_forbidden(self):
        assert OfferStatus.PENDING_REVIEW.can_transition_to(OfferStatus.PENDING_REVIEW) is False

    def test_approved_to_draft_forbidden(self):
        assert OfferStatus.APPROVED.can_transition_to(OfferStatus.DRAFT) is False

    def test_approved_to_approved_forbidden(self):
        assert OfferStatus.APPROVED.can_transition_to(OfferStatus.APPROVED) is False
