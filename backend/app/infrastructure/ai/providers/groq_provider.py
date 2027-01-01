"""
Implémentation du provider LLM Groq.

Groq expose une API REST compatible OpenAI (POST /openai/v1/chat/completions).
On utilise HTTPX directement plutôt que le SDK officiel pour :
- Garder le contrôle total sur les timeouts et la gestion d'erreurs.
- Éviter une dépendance lourde dont on n'utilise qu'un seul endpoint.
- Faciliter les tests (on peut mocker httpx.AsyncClient facilement).

Flux d'un appel :
    1. Charger le prompt système depuis le fichier texte versionné.
    2. Remplir le template utilisateur avec les données de l'appel.
    3. Envoyer la requête HTTP à l'API Groq.
    4. Parser la réponse JSON.
    5. Valider les champs attendus.
    6. Retourner LLMOfferResult ou LLMPublications.

Gestion des erreurs :
    - Timeout        → ExternalServiceError
    - HTTP 4xx/5xx   → ExternalServiceError
    - JSON invalide  → ExternalServiceError
    - Champs manquants dans la réponse → ExternalServiceError
    - Réponse vide   → ExternalServiceError
"""

from __future__ import annotations

import json
import logging
import pathlib
from datetime import date
from typing import Any

import httpx

from app.application.interfaces.llm_provider import (
    ILLMProvider,
    LLMOfferResult,
    LLMPublications,
)
from app.core.config import settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)

# Répertoire des prompts — chemin absolu relatif à ce fichier
_PROMPTS_DIR = pathlib.Path(__file__).parent.parent / "prompts"

_GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


# ── Chargement des prompts ────────────────────────────────────────────────────


def _load_prompt(category: str, filename: str) -> str:
    """
    Charge un fichier de prompt depuis le disque.

    Les fichiers de prompts sont versionnés dans Git et chargés
    à chaque appel (pas de cache en mémoire) pour permettre
    une mise à jour sans redémarrer le serveur en développement.
    """
    path = _PROMPTS_DIR / category / filename
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ExternalServiceError(
            "groq", f"Fichier de prompt introuvable : {path}"
        )


# ── Client HTTP ───────────────────────────────────────────────────────────────


def _build_client() -> httpx.AsyncClient:
    """Crée un client HTTPX configuré pour l'API Groq."""
    return httpx.AsyncClient(
        headers={
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
        },
        timeout=httpx.Timeout(
            connect=10.0,
            read=float(settings.groq_timeout),
            write=10.0,
            pool=5.0,
        ),
    )


# ── Appel API générique ───────────────────────────────────────────────────────


async def _chat_completion(
    system_prompt: str,
    user_prompt: str,
    model: str,
) -> str:
    """
    Envoie une requête chat/completions à l'API Groq et retourne
    le contenu textuel de la réponse.

    Raises:
        ExternalServiceError: Pour tout problème réseau, HTTP ou de format.
    """
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,       # Faible température pour réponses reproductibles
        "max_tokens": 2048,
        # Note: response_format json_object non supporté par tous les modèles
        # Le parser extrait le JSON du texte brut si nécessaire
    }

    try:
        async with _build_client() as client:
            response = await client.post(_GROQ_API_URL, json=payload)
    except httpx.TimeoutException as exc:
        raise ExternalServiceError(
            "groq",
            f"Timeout après {settings.groq_timeout}s : {exc}",
        ) from exc
    except httpx.RequestError as exc:
        raise ExternalServiceError(
            "groq", f"Erreur réseau : {exc}"
        ) from exc

    if response.status_code != 200:
        raise ExternalServiceError(
            "groq",
            f"HTTP {response.status_code} : {response.text[:200]}",
        )

    try:
        body = response.json()
    except json.JSONDecodeError as exc:
        raise ExternalServiceError(
            "groq", f"Réponse non-JSON : {response.text[:200]}"
        ) from exc

    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise ExternalServiceError(
            "groq", f"Structure de réponse inattendue : {body}"
        ) from exc

    if not content or not content.strip():
        raise ExternalServiceError("groq", "Le modèle a retourné une réponse vide.")

    logger.debug(
        "Groq response — model=%s tokens=%s",
        model,
        body.get("usage", {}).get("total_tokens", "?"),
    )

    return content.strip()


# ── Parsing des résultats ─────────────────────────────────────────────────────


def _extract_json(text: str) -> str:
    """
    Extrait le premier objet JSON valide d'un texte brut.

    Certains modèles (ex: Qwen avec thinking) ajoutent du texte
    avant/après le JSON. Cette fonction isole le bloc JSON.
    """
    import re
    # Cherche le premier { ... } de niveau 0
    start = text.find("{")
    if start == -1:
        return text  # sera rejeté par json.loads()
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return text[start:]  # JSON tronqué → sera rejeté par json.loads()


def _parse_offer_result(raw_json: str) -> LLMOfferResult:
    """
    Parse et valide la réponse JSON du modèle pour generate_offer().

    Tolère les champs manquants (null par défaut) mais lève une erreur
    si le JSON est malformé ou si le titre est absent.
    """
    try:
        data: dict[str, Any] = json.loads(_extract_json(raw_json))
    except json.JSONDecodeError as exc:
        raise ExternalServiceError(
            "groq", f"JSON invalide dans la réponse du modèle : {raw_json[:300]}"
        ) from exc

    title = data.get("title", "").strip()
    if not title:
        raise ExternalServiceError(
            "groq",
            "Le modèle n'a pas fourni de titre pour l'offre.",
        )

    # Parsing sécurisé des dates
    def _parse_date(value: Any) -> date | None:
        if not value or not isinstance(value, str):
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            logger.warning("Date invalide retournée par le modèle : %r", value)
            return None

    # Parsing sécurisé du prix
    def _parse_price(value: Any) -> float | None:
        if value is None:
            return None
        try:
            price = float(value)
            return price if price >= 0 else None
        except (ValueError, TypeError):
            return None

    return LLMOfferResult(
        title=title[:100],
        products=[p for p in data.get("products", []) if isinstance(p, str) and p.strip()],
        price=_parse_price(data.get("price")),
        discount=data.get("discount") or None,
        start_date=_parse_date(data.get("start_date")),
        end_date=_parse_date(data.get("end_date")),
        conditions=[c for c in data.get("conditions", []) if isinstance(c, str) and c.strip()],
    )


def _parse_publications(raw_json: str) -> LLMPublications:
    """
    Parse et valide la réponse JSON du modèle pour generate_publications().

    Lève une erreur si l'une des trois langues est absente ou vide.
    """
    try:
        data: dict[str, Any] = json.loads(_extract_json(raw_json))
    except json.JSONDecodeError as exc:
        raise ExternalServiceError(
            "groq", f"JSON invalide dans la réponse publications : {raw_json[:300]}"
        ) from exc

    fr = data.get("fr", "").strip()
    ar = data.get("ar", "").strip()
    derja = data.get("derja", "").strip()

    missing = [lang for lang, text in (("fr", fr), ("ar", ar), ("derja", derja)) if not text]
    if missing:
        raise ExternalServiceError(
            "groq",
            f"Publications manquantes dans la réponse : {missing}",
        )

    return LLMPublications(fr=fr, ar=ar, derja=derja)


# ── Provider ──────────────────────────────────────────────────────────────────


class GroqProvider(ILLMProvider):
    """
    Provider LLM utilisant l'API Groq (compatible OpenAI).

    Toutes les méthodes sont async et utilisent HTTPX pour ne pas
    bloquer la boucle d'événements FastAPI.
    """

    def __init__(self, model: str | None = None) -> None:
        self._model = model or settings.groq_model

    async def generate_offer(
        self,
        business_name: str,
        category: str,
        city: str,
        description: str,
    ) -> LLMOfferResult:
        """
        Extrait une offre structurée depuis la description naturelle.
        Appelle le modèle Groq avec le prompt offer_generation.
        """
        system_prompt = _load_prompt("offer_generation", "system.txt")
        user_template = _load_prompt("offer_generation", "user.txt")

        user_prompt = user_template.format(
            business_name=business_name,
            category=category,
            city=city,
            description=description,
        )

        logger.info(
            "GroqProvider.generate_offer — model=%s business=%r",
            self._model,
            business_name,
        )

        raw = await _chat_completion(system_prompt, user_prompt, self._model)
        return _parse_offer_result(raw)

    async def generate_publications(
        self,
        business_name: str,
        city: str,
        offer: "LLMOfferResult",
    ) -> LLMPublications:
        """
        Génère les trois publications FR/AR/Derja depuis l'offre structurée.
        """
        system_prompt = _load_prompt("publication_generation", "system.txt")
        user_template = _load_prompt("publication_generation", "user.txt")

        user_prompt = user_template.format(
            business_name=business_name,
            city=city,
            title=offer.title,
            products=", ".join(offer.products) if offer.products else "Non précisé",
            price=f"{offer.price} TND" if offer.price is not None else "Non précisé",
            discount=offer.discount or "Aucune",
            start_date=offer.start_date.isoformat() if offer.start_date else "Non précisée",
            end_date=offer.end_date.isoformat() if offer.end_date else "Non précisée",
            conditions=", ".join(offer.conditions) if offer.conditions else "Aucune",
        )

        logger.info(
            "GroqProvider.generate_publications — model=%s business=%r",
            self._model,
            business_name,
        )

        raw = await _chat_completion(system_prompt, user_prompt, self._model)
        return _parse_publications(raw)

    async def health_check(self) -> bool:
        """
        Vérifie l'accessibilité de l'API Groq avec un appel minimal.
        Retourne False sans lever d'exception — utilisé par /health.
        """
        if not settings.groq_api_key:
            logger.warning("GroqProvider.health_check — GROQ_API_KEY non configurée")
            return False
        try:
            await _chat_completion(
                system_prompt="Reply with the single word: ok",
                user_prompt="ping",
                model=self._model,
            )
            return True
        except ExternalServiceError as exc:
            logger.warning("GroqProvider.health_check failed: %s", exc.detail)
            return False
