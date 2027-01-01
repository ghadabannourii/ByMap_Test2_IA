"""
Tests unitaires — entités du domaine offre.

Couvre :
- BusinessInfo : validation des champs obligatoires
- GeneratedOffer : missing_fields, is_complete, validations prix/dates
- Publications : validation des trois langues
- Offer : can_approve, approve(), update_content(), historique
- Exceptions domaine : messages et types
"""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from app.domain.entities.offer import (
    BusinessInfo,
    GeneratedOffer,
    Offer,
    OfferHistoryEntry,
    Publications,
)
from app.domain.enums.offer_status import OfferStatus
from app.domain.exceptions.offer_exceptions import (
    CannotApproveOfferError,
    InvalidOfferFieldError,
    OfferAlreadyApprovedError,
    OfferNotFoundError,
)


# ── BusinessInfo ──────────────────────────────────────────────────────────────


class TestBusinessInfo:
    def test_valid_creation(self):
        b = BusinessInfo("Pizza House", "Pizzeria", "Tunis")
        assert b.business_name == "Pizza House"
        assert b.category == "Pizzeria"
        assert b.city == "Tunis"

    def test_empty_name_raises(self):
        with pytest.raises(ValueError, match="nom"):
            BusinessInfo("  ", "Pizzeria", "Tunis")

    def test_empty_category_raises(self):
        with pytest.raises(ValueError, match="catégorie"):
            BusinessInfo("Pizza House", "", "Tunis")

    def test_empty_city_raises(self):
        with pytest.raises(ValueError, match="ville"):
            BusinessInfo("Pizza House", "Pizzeria", "   ")

    def test_frozen_immutable(self):
        b = BusinessInfo("Pizza House", "Pizzeria", "Tunis")
        with pytest.raises(Exception):
            b.business_name = "Other"  # type: ignore[misc]

    def test_equality(self):
        b1 = BusinessInfo("Pizza House", "Pizzeria", "Tunis")
        b2 = BusinessInfo("Pizza House", "Pizzeria", "Tunis")
        assert b1 == b2


# ── GeneratedOffer ─────────────────────────────────────────────────────────────


class TestGeneratedOffer:
    def test_complete_offer_no_missing_fields(self, sample_generated_offer: GeneratedOffer):
        assert sample_generated_offer.missing_fields == []
        assert sample_generated_offer.is_complete is True

    def test_missing_fields_all_null(self):
        offer = GeneratedOffer(
            title="Promo",
            products=(),
            price=None,
            discount=None,
            start_date=None,
            end_date=None,
            conditions=(),
        )
        missing = offer.missing_fields
        assert "produits" in missing
        assert "prix" in missing
        assert "date_debut" in missing
        assert "date_fin" in missing
        assert "conditions" in missing
        assert offer.is_complete is False

    def test_negative_price_raises(self):
        with pytest.raises(ValueError, match="positif"):
            GeneratedOffer(
                title="Test",
                products=("p",),
                price=-5.0,
                discount=None,
                start_date=None,
                end_date=None,
                conditions=(),
            )

    def test_end_before_start_raises(self):
        with pytest.raises(ValueError, match="date de fin"):
            GeneratedOffer(
                title="Test",
                products=("p",),
                price=10.0,
                discount=None,
                start_date=date(2027, 3, 1),
                end_date=date(2027, 2, 1),
                conditions=(),
            )

    def test_same_start_end_valid(self):
        """Une offre valide un seul jour (start == end)."""
        offer = GeneratedOffer(
            title="Test",
            products=("p",),
            price=10.0,
            discount=None,
            start_date=date(2027, 2, 1),
            end_date=date(2027, 2, 1),
            conditions=("cond",),
        )
        assert offer.is_complete is True

    def test_empty_title_raises(self):
        with pytest.raises(ValueError):
            GeneratedOffer(
                title="   ",
                products=("p",),
                price=10.0,
                discount=None,
                start_date=None,
                end_date=None,
                conditions=(),
            )

    def test_zero_price_is_valid(self):
        """Un prix à 0 (gratuit) est valide."""
        offer = GeneratedOffer(
            title="Cadeau",
            products=("Surprise",),
            price=0.0,
            discount=None,
            start_date=date(2027, 2, 1),
            end_date=date(2027, 2, 28),
            conditions=("Sur présentation",),
        )
        assert offer.price == 0.0
        assert offer.is_complete is True


# ── Publications ──────────────────────────────────────────────────────────────


class TestPublications:
    def test_valid_creation(self, sample_publications: Publications):
        assert sample_publications.fr != ""
        assert sample_publications.ar != ""
        assert sample_publications.derja != ""

    def test_all_texts_dict(self, sample_publications: Publications):
        d = sample_publications.all_texts
        assert set(d.keys()) == {"fr", "ar", "derja"}
        assert d["fr"] == sample_publications.fr

    def test_empty_fr_raises(self):
        with pytest.raises(ValueError, match="fr"):
            Publications(fr="", ar="AR text", derja="DJ text")

    def test_empty_ar_raises(self):
        with pytest.raises(ValueError, match="ar"):
            Publications(fr="FR text", ar="  ", derja="DJ text")

    def test_empty_derja_raises(self):
        with pytest.raises(ValueError, match="derja"):
            Publications(fr="FR text", ar="AR text", derja="")


# ── Offer ─────────────────────────────────────────────────────────────────────


class TestOffer:
    def test_can_approve_complete_no_warnings(self, sample_offer: Offer):
        assert sample_offer.can_approve is True

    def test_cannot_approve_with_missing_fields(
        self,
        sample_business_info: BusinessInfo,
        sample_publications: Publications,
    ):
        incomplete = GeneratedOffer(
            title="Test",
            products=(),
            price=None,
            discount=None,
            start_date=None,
            end_date=None,
            conditions=(),
        )
        now = datetime.now(tz=timezone.utc)
        offer = Offer(
            id="offre-002",
            business=sample_business_info,
            offer=incomplete,
            publications=sample_publications,
            status=OfferStatus.PENDING_REVIEW,
            warnings=[],
            created_at=now,
            updated_at=now,
            history=[],
        )
        assert offer.can_approve is False

    def test_cannot_approve_with_active_warnings(self, sample_offer: Offer):
        sample_offer.warnings = ["Une promesse absolue détectée."]
        assert sample_offer.can_approve is False

    def test_cannot_approve_when_already_approved(self, sample_offer: Offer):
        sample_offer.status = OfferStatus.APPROVED
        assert sample_offer.can_approve is False

    def test_approve_changes_status(self, sample_offer: Offer):
        sample_offer.approve()
        assert sample_offer.status == OfferStatus.APPROVED

    def test_approve_adds_history_entry(self, sample_offer: Offer):
        initial_len = len(sample_offer.history)
        sample_offer.approve()
        assert len(sample_offer.history) == initial_len + 1
        assert "validée" in sample_offer.history[-1].label.lower()

    def test_approve_raises_when_missing_fields(
        self,
        sample_business_info: BusinessInfo,
        sample_publications: Publications,
    ):
        incomplete = GeneratedOffer(
            title="Test", products=(), price=None,
            discount=None, start_date=None, end_date=None, conditions=(),
        )
        now = datetime.now(tz=timezone.utc)
        offer = Offer(
            id="offre-003",
            business=sample_business_info,
            offer=incomplete,
            publications=sample_publications,
            status=OfferStatus.PENDING_REVIEW,
            warnings=[],
            created_at=now,
            updated_at=now,
            history=[],
        )
        with pytest.raises(CannotApproveOfferError) as exc_info:
            offer.approve()
        assert "offre-003" in exc_info.value.message
        assert len(exc_info.value.reasons) > 0

    def test_update_content_adds_history(
        self,
        sample_offer: Offer,
        sample_generated_offer: GeneratedOffer,
        sample_publications: Publications,
    ):
        initial_len = len(sample_offer.history)
        sample_offer.update_content(sample_generated_offer, sample_publications, [])
        assert len(sample_offer.history) == initial_len + 1

    def test_update_content_after_approval_reverts_to_pending(
        self,
        sample_offer: Offer,
        sample_generated_offer: GeneratedOffer,
        sample_publications: Publications,
    ):
        sample_offer.approve()
        assert sample_offer.status == OfferStatus.APPROVED
        sample_offer.update_content(sample_generated_offer, sample_publications, [])
        assert sample_offer.status == OfferStatus.PENDING_REVIEW

    def test_update_content_pending_stays_pending(
        self,
        sample_offer: Offer,
        sample_generated_offer: GeneratedOffer,
        sample_publications: Publications,
    ):
        assert sample_offer.status == OfferStatus.PENDING_REVIEW
        sample_offer.update_content(sample_generated_offer, sample_publications, [])
        assert sample_offer.status == OfferStatus.PENDING_REVIEW

    def test_repr_contains_id_and_status(self, sample_offer: Offer):
        r = repr(sample_offer)
        assert "offre-test-001" in r
        assert "pending_review" in r


# ── OfferHistoryEntry ─────────────────────────────────────────────────────────


class TestOfferHistoryEntry:
    def test_to_dict_structure(self):
        entry = OfferHistoryEntry("Offre générée")
        d = entry.to_dict()
        assert "label" in d
        assert "date" in d
        assert d["label"] == "Offre générée"
        assert "T" in d["date"]  # Format ISO 8601 avec timestamp


# ── Exceptions domaine ────────────────────────────────────────────────────────


class TestDomainExceptions:
    def test_offer_not_found_error(self):
        exc = OfferNotFoundError("offre-999")
        assert exc.offer_id == "offre-999"
        assert "999" in exc.message
        assert exc.resource == "Offre"

    def test_cannot_approve_error(self):
        exc = CannotApproveOfferError("offre-001", ["prix manquant", "1 avertissement"])
        assert exc.offer_id == "offre-001"
        assert len(exc.reasons) == 2
        assert "prix manquant" in exc.message

    def test_cannot_approve_empty_reasons(self):
        exc = CannotApproveOfferError("offre-001", [])
        assert "conditions non remplies" in exc.message

    def test_offer_already_approved_error(self):
        exc = OfferAlreadyApprovedError("offre-001")
        assert "offre-001" in exc.message
        assert "déjà validée" in exc.message

    def test_invalid_offer_field_error(self):
        exc = InvalidOfferFieldError("end_date", "doit être après la date de début")
        assert exc.field == "end_date"
        assert "end_date" in exc.message
