"""
Tests unitaires — parsing des réponses JSON du LLM Groq.

Couvre :
- _parse_offer_result() : parsing complet, nulls, date invalide, prix négatif
- _parse_publications() : 3 langues, langue manquante
- _extract_json() : extraction depuis texte avec préambule
- Erreurs ExternalServiceError pour réponses invalides
"""

from __future__ import annotations

import json
from datetime import date

import pytest

from app.core.exceptions import ExternalServiceError
from app.infrastructure.ai.providers.groq_provider import (
    _extract_json,
    _parse_offer_result,
    _parse_publications,
)


class TestParseOfferResult:
    def test_complete_valid_response(self):
        raw = json.dumps({
            "title": "Pizza thon : 2 achetées, 1 offerte",
            "products": ["Pizza thon", "Pizza 4 fromages"],
            "price": 12.5,
            "discount": "2 achetées, 1 offerte",
            "start_date": "2027-02-15",
            "end_date": "2027-02-17",
            "conditions": ["Sur présentation du flyer"],
        })
        result = _parse_offer_result(raw)
        assert result.title == "Pizza thon : 2 achetées, 1 offerte"
        assert result.price == 12.5
        assert result.start_date == date(2027, 2, 15)
        assert result.end_date == date(2027, 2, 17)
        assert list(result.products) == ["Pizza thon", "Pizza 4 fromages"]
        assert list(result.conditions) == ["Sur présentation du flyer"]

    def test_all_null_optional_fields(self):
        raw = json.dumps({
            "title": "Promo simple",
            "products": [],
            "price": None,
            "discount": None,
            "start_date": None,
            "end_date": None,
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert result.price is None
        assert result.start_date is None
        assert result.end_date is None
        assert result.discount is None
        assert result.products == []

    def test_empty_title_raises(self):
        raw = json.dumps({"title": "", "products": [], "price": None,
                          "discount": None, "start_date": None,
                          "end_date": None, "conditions": []})
        with pytest.raises(ExternalServiceError, match="titre"):
            _parse_offer_result(raw)

    def test_whitespace_title_raises(self):
        raw = json.dumps({"title": "   ", "products": []})
        with pytest.raises(ExternalServiceError):
            _parse_offer_result(raw)

    def test_invalid_json_raises(self):
        with pytest.raises(ExternalServiceError, match="JSON"):
            _parse_offer_result("{ invalid json }")

    def test_invalid_date_format_returns_none(self):
        """Une date malformée est ignorée silencieusement (retourne None)."""
        raw = json.dumps({
            "title": "Test",
            "products": [],
            "price": None,
            "discount": None,
            "start_date": "not-a-date",
            "end_date": "32/13/2027",
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert result.start_date is None
        assert result.end_date is None

    def test_negative_price_returns_none(self):
        """Un prix négatif retourné par le LLM est ignoré."""
        raw = json.dumps({
            "title": "Test",
            "products": [],
            "price": -10,
            "discount": None,
            "start_date": None,
            "end_date": None,
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert result.price is None

    def test_price_as_string_ignored(self):
        """Un prix non-numérique retourné par le LLM est ignoré."""
        raw = json.dumps({
            "title": "Test",
            "products": [],
            "price": "douze dinars",
            "discount": None,
            "start_date": None,
            "end_date": None,
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert result.price is None

    def test_title_truncated_to_100_chars(self):
        long_title = "A" * 150
        raw = json.dumps({
            "title": long_title,
            "products": [],
            "price": None,
            "discount": None,
            "start_date": None,
            "end_date": None,
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert len(result.title) == 100

    def test_empty_string_products_filtered(self):
        """Les produits vides ou espaces sont filtrés."""
        raw = json.dumps({
            "title": "Test",
            "products": ["Pizza thon", "  ", "", "Coca"],
            "price": None,
            "discount": None,
            "start_date": None,
            "end_date": None,
            "conditions": [],
        })
        result = _parse_offer_result(raw)
        assert list(result.products) == ["Pizza thon", "Coca"]

    def test_missing_title_key_raises(self):
        raw = json.dumps({"products": ["p"], "price": None})
        with pytest.raises(ExternalServiceError):
            _parse_offer_result(raw)


class TestParsePublications:
    def test_valid_all_three_languages(self):
        raw = json.dumps({
            "fr": "Offre chez Pizza House !",
            "ar": "عرض في بيتزا هاوس!",
            "derja": "Offre 3and Pizza House!",
        })
        result = _parse_publications(raw)
        assert result.fr == "Offre chez Pizza House !"
        assert result.ar == "عرض في بيتزا هاوس!"
        assert result.derja == "Offre 3and Pizza House!"

    def test_missing_fr_raises(self):
        raw = json.dumps({"fr": "", "ar": "AR", "derja": "DJ"})
        with pytest.raises(ExternalServiceError, match="manquantes"):
            _parse_publications(raw)

    def test_missing_ar_raises(self):
        raw = json.dumps({"fr": "FR", "ar": "  ", "derja": "DJ"})
        with pytest.raises(ExternalServiceError):
            _parse_publications(raw)

    def test_missing_derja_raises(self):
        raw = json.dumps({"fr": "FR", "ar": "AR", "derja": ""})
        with pytest.raises(ExternalServiceError, match="derja"):
            _parse_publications(raw)

    def test_missing_key_raises(self):
        raw = json.dumps({"fr": "FR only"})
        with pytest.raises(ExternalServiceError):
            _parse_publications(raw)

    def test_invalid_json_raises(self):
        with pytest.raises(ExternalServiceError):
            _parse_publications("not json at all")


class TestExtractJson:
    def test_clean_json_returned_as_is(self):
        raw = '{"title": "Test", "price": 12.0}'
        extracted = _extract_json(raw)
        assert json.loads(extracted)["title"] == "Test"

    def test_json_with_preamble_extracted(self):
        """Le modèle peut ajouter du texte avant le JSON."""
        raw = 'Voici la réponse :\n\n{"title": "Test", "price": 5}'
        extracted = _extract_json(raw)
        assert json.loads(extracted)["price"] == 5

    def test_json_with_postamble_extracted(self):
        raw = '{"title": "Test"}\n\nJ\'espère que cela répond à votre demande.'
        extracted = _extract_json(raw)
        assert json.loads(extracted)["title"] == "Test"

    def test_json_with_both_preamble_and_postamble(self):
        raw = "Thinking...\n\n{\"ok\": true}\n\nDone."
        extracted = _extract_json(raw)
        assert json.loads(extracted)["ok"] is True

    def test_no_json_returns_original(self):
        raw = "Pas de JSON ici du tout"
        result = _extract_json(raw)
        assert result == raw

    def test_nested_json_extracted_correctly(self):
        raw = 'Prefix {"outer": {"inner": 1}} suffix'
        extracted = _extract_json(raw)
        parsed = json.loads(extracted)
        assert parsed["outer"]["inner"] == 1
