"""
Tests unitaires — guardrails (détection d'avertissements).

Couvre Offer.detect_warnings() :
- Superlatifs absolus (meilleur, imbattable, garanti, 100%, n°1)
- "Gratuit" avec achat requis
- Contradiction de dates (end < start)
- Cas propres (aucun avertissement)
- Combinaisons multiples
"""

from __future__ import annotations

from datetime import date

import pytest

from app.domain.entities.offer import GeneratedOffer, Offer


def _make_offer(
    title: str = "Promotion",
    products: tuple = ("Produit",),
    price: float | None = 10.0,
    discount: str | None = None,
    start_date: date | None = date(2027, 2, 1),
    end_date: date | None = date(2027, 2, 28),
    conditions: tuple = ("condition",),
) -> GeneratedOffer:
    """Fabrique une GeneratedOffer sans lever d'exception pour les tests."""
    return GeneratedOffer(
        title=title,
        products=products,
        price=price,
        discount=discount,
        start_date=start_date,
        end_date=end_date,
        conditions=conditions,
    )


class TestGuardrailsSuperlatifs:
    def test_meilleur_detected(self):
        offer = _make_offer(title="Le meilleur pizza de Tunis")
        warnings = Offer.detect_warnings(offer, "Le meilleur pizza de Tunis")
        assert len(warnings) == 1
        assert "absolue" in warnings[0]

    def test_imbattable_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "Prix imbattable garanti")
        assert len(warnings) >= 1
        assert any("absolue" in w for w in warnings)

    def test_garanti_detected(self):
        offer = _make_offer(title="Qualité garantie")
        warnings = Offer.detect_warnings(offer, "Qualité garantie")
        assert any("absolue" in w for w in warnings)

    def test_100_percent_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "100% naturel garanti")
        assert any("absolue" in w for w in warnings)

    def test_n1_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "N°1 en Tunisie")
        assert any("absolue" in w for w in warnings)

    def test_no_superlatif_clean(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "Pizza thon 2 achetées 1 offerte")
        assert warnings == []

    def test_case_insensitive(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "LE MEILLEUR CAFÉ")
        assert any("absolue" in w for w in warnings)


class TestGuardrailsGratuit:
    def test_gratuit_with_achat_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "Gratuit pour tout achat de 20 DT")
        assert any("gratuit" in w.lower() for w in warnings)

    def test_gratuit_with_commander_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "Café gratuit si vous commandez 2 pizzas")
        assert any("gratuit" in w.lower() for w in warnings)

    def test_gratuit_alone_no_warning(self):
        """'Gratuit' seul sans mention d'achat ne déclenche pas d'alerte."""
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "Service de livraison gratuit")
        # Pas de mention d'achat → pas d'alerte guardrail "gratuit+achat"
        assert not any("gratuit" in w.lower() and "achat" in w.lower() for w in warnings)

    def test_offert_with_achat_detected(self):
        offer = _make_offer()
        warnings = Offer.detect_warnings(offer, "1 gratuite pour tout achat")
        assert any("gratuit" in w.lower() for w in warnings)


class TestGuardrailsDates:
    def test_end_before_start_detected(self):
        """
        detect_warnings() détecte une contradiction de dates.
        On crée une offre valide, puis on simule un état incohérent
        en utilisant object.__setattr__ pour contourner le frozen dataclass.
        """
        offer = _make_offer(
            start_date=date(2027, 2, 1),
            end_date=date(2027, 2, 28),
        )
        # Simuler une contradiction : fin avant début
        # object.__setattr__ contourne la protection frozen sans déclencher __post_init__
        object.__setattr__(offer, "end_date", date(2027, 1, 1))
        warnings = Offer.detect_warnings(offer, "Promo")
        assert any("date" in w.lower() for w in warnings)

    def test_valid_dates_no_warning(self):
        offer = _make_offer(
            start_date=date(2027, 2, 1),
            end_date=date(2027, 2, 28),
        )
        warnings = Offer.detect_warnings(offer, "Promo normale")
        assert warnings == []

    def test_no_dates_no_warning(self):
        offer = _make_offer(start_date=None, end_date=None)
        warnings = Offer.detect_warnings(offer, "Promo sans dates")
        assert warnings == []


class TestGuardrailsCombinations:
    def test_multiple_warnings_cumulated(self):
        """Superlatif + gratuit avec achat → deux avertissements distincts."""
        offer = _make_offer()
        description = "Le meilleur café gratuit pour tout achat de 20 DT"
        warnings = Offer.detect_warnings(offer, description)
        assert len(warnings) >= 2

    def test_clean_description_no_warnings(self):
        offer = _make_offer()
        description = "Pizza thon 12 DT, 2 achetées 1 offerte ce week-end"
        warnings = Offer.detect_warnings(offer, description)
        assert warnings == []

    def test_conditions_field_also_scanned(self):
        """Les conditions de l'offre sont aussi analysées pour les superlatifs."""
        offer = _make_offer(conditions=("Qualité garantie et imbattable",))
        warnings = Offer.detect_warnings(offer, "Promo normale")
        assert any("absolue" in w for w in warnings)
