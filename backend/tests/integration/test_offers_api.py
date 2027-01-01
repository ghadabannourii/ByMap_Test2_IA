"""
Tests d'intégration — endpoints REST de l'API offres.

Ces tests couvrent le flux complet HTTP → FastAPI → use case → repository → SQLite.
Ils utilisent :
- Une base SQLite en mémoire (isolation totale entre tests)
- Le StubLLMProvider (aucun appel réseau vers Groq)
- httpx.AsyncClient + ASGITransport (aucun serveur réseau)

Chaque classe de test reçoit un api_client frais (fixture de conftest.py).
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ── Payload de base ───────────────────────────────────────────────────────────

GENERATE_PAYLOAD = {
    "business_name": "Pizza House",
    "category": "Pizzeria",
    "city": "Tunis",
    "description": "Pizza thon 12 DT, 2 achetees 1 offerte ce week-end seulement.",
}


# ── Health check ──────────────────────────────────────────────────────────────


class TestHealthCheck:
    async def test_health_returns_ok(self, api_client: AsyncClient):
        r = await api_client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert "env" in body
        assert "version" in body

    async def test_root_returns_docs_link(self, api_client: AsyncClient):
        r = await api_client.get("/")
        assert r.status_code == 200
        assert "/docs" in r.json()["docs"]


# ── POST /api/v1/offers ───────────────────────────────────────────────────────


class TestGenerateOffer:
    async def test_generate_returns_201(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        assert r.status_code == 201

    async def test_generate_returns_pending_review_status(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        assert r.json()["status"] == "pending_review"

    async def test_generate_preserves_business_info(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        business = r.json()["business"]
        assert business["business_name"] == "Pizza House"
        assert business["category"] == "Pizzeria"
        assert business["city"] == "Tunis"

    async def test_generate_returns_id(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        assert r.json()["id"].startswith("offre-")

    async def test_generate_returns_all_three_publications(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        pubs = r.json()["publications"]
        assert len(pubs["fr"]) > 0
        assert len(pubs["ar"]) > 0
        assert len(pubs["derja"]) > 0

    async def test_generate_returns_missing_fields_list(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        assert isinstance(r.json()["missing_fields"], list)

    async def test_generate_returns_warnings_list(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        assert isinstance(r.json()["warnings"], list)

    async def test_generate_has_history_entry(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        history = r.json()["history"]
        assert len(history) >= 1
        assert "label" in history[0]
        assert "date" in history[0]

    async def test_generate_description_too_short_returns_422(self, api_client: AsyncClient):
        payload = {**GENERATE_PAYLOAD, "description": "court"}
        r = await api_client.post("/api/v1/offers", json=payload)
        assert r.status_code == 422

    async def test_generate_missing_business_name_returns_422(self, api_client: AsyncClient):
        payload = {k: v for k, v in GENERATE_PAYLOAD.items() if k != "business_name"}
        r = await api_client.post("/api/v1/offers", json=payload)
        assert r.status_code == 422

    async def test_generate_empty_description_returns_422(self, api_client: AsyncClient):
        payload = {**GENERATE_PAYLOAD, "description": ""}
        r = await api_client.post("/api/v1/offers", json=payload)
        assert r.status_code == 422

    async def test_generated_offer_persisted(self, api_client: AsyncClient):
        """L'offre créée doit être récupérable via GET."""
        post_r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        offer_id = post_r.json()["id"]
        get_r = await api_client.get(f"/api/v1/offers/{offer_id}")
        assert get_r.status_code == 200
        assert get_r.json()["id"] == offer_id


# ── GET /api/v1/offers ────────────────────────────────────────────────────────


class TestListOffers:
    async def test_empty_list_initially(self, api_client: AsyncClient):
        r = await api_client.get("/api/v1/offers")
        assert r.status_code == 200
        assert r.json()["total"] == 0
        assert r.json()["items"] == []

    async def test_list_after_generation(self, api_client: AsyncClient):
        await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        r = await api_client.get("/api/v1/offers")
        assert r.json()["total"] == 1
        assert len(r.json()["items"]) == 1

    async def test_pagination_metadata(self, api_client: AsyncClient):
        await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        r = await api_client.get("/api/v1/offers?limit=10&offset=0")
        body = r.json()
        assert body["limit"] == 10
        assert body["offset"] == 0
        assert "has_more" in body

    async def test_filter_by_status_pending_review(self, api_client: AsyncClient):
        await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        r = await api_client.get("/api/v1/offers?status=pending_review")
        assert r.json()["total"] == 1

    async def test_filter_by_status_approved_empty(self, api_client: AsyncClient):
        await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        r = await api_client.get("/api/v1/offers?status=approved")
        assert r.json()["total"] == 0

    async def test_filter_by_status_draft_empty(self, api_client: AsyncClient):
        await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        r = await api_client.get("/api/v1/offers?status=draft")
        assert r.json()["total"] == 0

    async def test_invalid_limit_returns_422(self, api_client: AsyncClient):
        r = await api_client.get("/api/v1/offers?limit=0")
        assert r.status_code == 422

    async def test_limit_above_max_returns_422(self, api_client: AsyncClient):
        r = await api_client.get("/api/v1/offers?limit=200")
        assert r.status_code == 422


# ── GET /api/v1/offers/{id} ───────────────────────────────────────────────────


class TestGetOfferById:
    async def test_get_existing_offer(self, api_client: AsyncClient):
        post_r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        offer_id = post_r.json()["id"]
        r = await api_client.get(f"/api/v1/offers/{offer_id}")
        assert r.status_code == 200
        assert r.json()["id"] == offer_id

    async def test_get_nonexistent_returns_404(self, api_client: AsyncClient):
        r = await api_client.get("/api/v1/offers/offre-inexistant-xyz")
        assert r.status_code == 404

    async def test_404_error_structure(self, api_client: AsyncClient):
        r = await api_client.get("/api/v1/offers/offre-nope")
        body = r.json()
        assert body["error"] == "not_found"
        assert "detail" in body

    async def test_get_returns_full_offer_structure(self, api_client: AsyncClient):
        post_r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        offer_id = post_r.json()["id"]
        r = await api_client.get(f"/api/v1/offers/{offer_id}")
        body = r.json()
        assert all(key in body for key in [
            "id", "business", "offer", "publications",
            "missing_fields", "warnings", "status",
            "created_at", "updated_at", "history",
        ])


# ── PATCH /api/v1/offers/{id} ─────────────────────────────────────────────────


class TestUpdateOffer:
    async def _create_offer(self, api_client: AsyncClient) -> str:
        r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        return r.json()["id"]

    async def test_patch_price(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={"price": 15.0})
        assert r.status_code == 200
        assert r.json()["offer"]["price"] == 15.0

    async def test_patch_title(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={"title": "Nouveau titre"})
        assert r.status_code == 200
        assert r.json()["offer"]["title"] == "Nouveau titre"

    async def test_patch_publications(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={
            "publication_fr": "Nouvelle publication FR",
        })
        assert r.status_code == 200
        assert r.json()["publications"]["fr"] == "Nouvelle publication FR"

    async def test_patch_negative_price_returns_422(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={"price": -5})
        assert r.status_code == 422

    async def test_patch_status_stays_pending_review(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={"price": 10.0})
        assert r.json()["status"] == "pending_review"

    async def test_patch_nonexistent_returns_404(self, api_client: AsyncClient):
        r = await api_client.patch("/api/v1/offers/offre-nope", json={"price": 10.0})
        assert r.status_code == 404

    async def test_patch_adds_history_entry(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        initial_history = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()["history"]
        await api_client.patch(f"/api/v1/offers/{offer_id}", json={"price": 10.0})
        updated = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()
        assert len(updated["history"]) == len(initial_history) + 1

    async def test_patch_partial_preserves_other_fields(self, api_client: AsyncClient):
        offer_id = await self._create_offer(api_client)
        original = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()
        await api_client.patch(f"/api/v1/offers/{offer_id}", json={"price": 20.0})
        updated = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()
        # Le titre ne doit pas avoir changé
        assert updated["offer"]["title"] == original["offer"]["title"]


# ── POST /api/v1/offers/{id}/approve ─────────────────────────────────────────


class TestApproveOffer:
    async def _create_complete_offer(self, api_client: AsyncClient) -> str:
        """Crée et complète une offre pour qu'elle puisse être approuvée."""
        post_r = await api_client.post("/api/v1/offers", json=GENERATE_PAYLOAD)
        offer_id = post_r.json()["id"]
        # Remplir les champs manquants pour permettre l'approbation
        await api_client.patch(f"/api/v1/offers/{offer_id}", json={
            "products": ["Pizza thon"],
            "price": 12.0,
            "start_date": "2027-02-01",
            "end_date": "2027-02-28",
            "conditions": ["Sur presentation du flyer"],
        })
        return offer_id

    async def test_approve_complete_offer_returns_200(self, api_client: AsyncClient):
        offer_id = await self._create_complete_offer(api_client)
        r = await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        assert r.status_code == 200

    async def test_approve_changes_status_to_approved(self, api_client: AsyncClient):
        offer_id = await self._create_complete_offer(api_client)
        r = await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        assert r.json()["status"] == "approved"

    async def test_approve_is_idempotent(self, api_client: AsyncClient):
        """Approuver deux fois retourne 200 sans erreur."""
        offer_id = await self._create_complete_offer(api_client)
        await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        r = await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        assert r.status_code == 200
        assert r.json()["status"] == "approved"

    async def test_approve_nonexistent_returns_404(self, api_client: AsyncClient):
        r = await api_client.post("/api/v1/offers/offre-nope/approve")
        assert r.status_code == 404

    async def test_approve_incomplete_offer_returns_409(self, api_client: AsyncClient):
        """Une offre avec champs manquants ne peut pas être approuvée."""
        post_r = await api_client.post("/api/v1/offers", json={
            **GENERATE_PAYLOAD,
            "description": "Promo simple sans dates ni prix explicites.",
        })
        offer_id = post_r.json()["id"]
        # Ne pas compléter les champs — tenter d'approuver directement
        missing = post_r.json()["missing_fields"]
        if missing:
            r = await api_client.post(f"/api/v1/offers/{offer_id}/approve")
            assert r.status_code == 409
            assert r.json()["error"] == "conflict"

    async def test_update_after_approval_reverts_to_pending(self, api_client: AsyncClient):
        offer_id = await self._create_complete_offer(api_client)
        await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        r = await api_client.patch(f"/api/v1/offers/{offer_id}", json={"title": "Modifié"})
        assert r.json()["status"] == "pending_review"

    async def test_approve_adds_history_entry(self, api_client: AsyncClient):
        offer_id = await self._create_complete_offer(api_client)
        before = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()["history"]
        await api_client.post(f"/api/v1/offers/{offer_id}/approve")
        after = (await api_client.get(f"/api/v1/offers/{offer_id}")).json()["history"]
        assert len(after) == len(before) + 1
        assert "validée" in after[-1]["label"].lower()
