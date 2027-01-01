"""
Implémentation du provider LLM Ollama (fallback local).

Ollama permet de faire tourner des modèles LLM localement (sans cloud,
sans coût, sans clé API). Utile pour :
- Développement hors ligne.
- Tests sans consommer de crédits Groq.
- Environnements sans accès internet.

Ollama expose une API REST compatible OpenAI sur http://localhost:11434.
On réutilise la même logique de chargement des prompts et de parsing
que GroqProvider — seul l'endpoint et l'authentification changent.

Prérequis pour utiliser ce provider :
1. Installer Ollama : https://ollama.ai
2. Télécharger un modèle : ollama pull llama3.2
3. Démarrer Ollama (démarre automatiquement en arrière-plan sur Windows)
4. Configurer dans .env : LLM_PROVIDER=ollama
"""

from __future__ import annotations

import logging

import httpx

from app.application.interfaces.llm_provider import (
    ILLMProvider,
    LLMOfferResult,
    LLMPublications,
)
from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.infrastructure.ai.providers.groq_provider import (
    _load_prompt,
    _parse_offer_result,
    _parse_publications,
)

logger = logging.getLogger(__name__)


async def _ollama_chat_completion(
    system_prompt: str,
    user_prompt: str,
    model: str,
    base_url: str,
    timeout: int,
) -> str:
    """
    Envoie une requête chat/completions à l'API Ollama locale.

    L'endpoint /api/chat d'Ollama est compatible avec le format
    OpenAI (messages system/user), mais n'utilise pas de Bearer token.

    Raises:
        ExternalServiceError: Timeout, connexion refusée, JSON invalide.
    """
    import json

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",           # Force la sortie JSON (Ollama natif)
        "options": {
            "temperature": 0.2,
            "num_predict": 1024,
        },
    }

    url = f"{base_url.rstrip('/')}/api/chat"

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(connect=5.0, read=float(timeout), write=10.0, pool=5.0)
        ) as client:
            response = await client.post(url, json=payload)
    except httpx.ConnectError as exc:
        raise ExternalServiceError(
            "ollama",
            f"Impossible de se connecter à Ollama sur {base_url}. "
            "Vérifiez qu'Ollama est démarré.",
        ) from exc
    except httpx.TimeoutException as exc:
        raise ExternalServiceError(
            "ollama",
            f"Timeout après {timeout}s. Le modèle '{model}' est peut-être trop lent.",
        ) from exc

    if response.status_code != 200:
        raise ExternalServiceError(
            "ollama",
            f"HTTP {response.status_code} : {response.text[:200]}",
        )

    try:
        body = response.json()
        content = body["message"]["content"]
    except (json.JSONDecodeError, KeyError) as exc:
        raise ExternalServiceError(
            "ollama",
            f"Structure de réponse inattendue : {response.text[:200]}",
        ) from exc

    if not content or not content.strip():
        raise ExternalServiceError("ollama", "Le modèle a retourné une réponse vide.")

    logger.debug(
        "Ollama response — model=%s eval_count=%s",
        model,
        body.get("eval_count", "?"),
    )

    return content.strip()


class OllamaProvider(ILLMProvider):
    """
    Provider LLM utilisant Ollama (inférence locale).

    Réutilise les mêmes prompts et parsers que GroqProvider.
    Seul l'appel HTTP diffère (endpoint + pas d'authentification).
    """

    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        timeout: int | None = None,
    ) -> None:
        self._model = model or settings.ollama_model
        self._base_url = base_url or settings.ollama_base_url
        self._timeout = timeout or settings.ollama_timeout

    async def generate_offer(
        self,
        business_name: str,
        category: str,
        city: str,
        description: str,
    ) -> LLMOfferResult:
        """Extrait l'offre structurée via le modèle Ollama local."""
        system_prompt = _load_prompt("offer_generation", "system.txt")
        user_template = _load_prompt("offer_generation", "user.txt")

        user_prompt = user_template.format(
            business_name=business_name,
            category=category,
            city=city,
            description=description,
        )

        logger.info(
            "OllamaProvider.generate_offer — model=%s base_url=%s",
            self._model,
            self._base_url,
        )

        raw = await _ollama_chat_completion(
            system_prompt, user_prompt, self._model, self._base_url, self._timeout
        )
        return _parse_offer_result(raw)

    async def generate_publications(
        self,
        business_name: str,
        city: str,
        offer: LLMOfferResult,
    ) -> LLMPublications:
        """Génère les publications FR/AR/Derja via le modèle Ollama local."""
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
            "OllamaProvider.generate_publications — model=%s",
            self._model,
        )

        raw = await _ollama_chat_completion(
            system_prompt, user_prompt, self._model, self._base_url, self._timeout
        )
        return _parse_publications(raw)

    async def health_check(self) -> bool:
        """
        Vérifie qu'Ollama est accessible en appelant GET /api/tags
        (endpoint de listing des modèles installés — léger, pas d'inférence).
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self._base_url.rstrip('/')}/api/tags")
                return r.status_code == 200
        except Exception as exc:
            logger.warning("OllamaProvider.health_check failed: %s", exc)
            return False
