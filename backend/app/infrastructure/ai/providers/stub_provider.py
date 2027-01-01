"""
Provider LLM stub (bouchon) pour le développement et les tests.

Retourne des données prédéfinies sans effectuer aucun appel réseau.
Utilisé en Phase 5 pour que les endpoints soient testables immédiatement,
avant l'implémentation des vrais providers (Groq, Ollama) en Phase 7.

Ce stub respecte l'interface ILLMProvider : les use cases n'ont aucune
idée qu'ils reçoivent un stub plutôt que le vrai Groq.
"""

from __future__ import annotations

from app.application.interfaces.llm_provider import (
    ILLMProvider,
    LLMOfferResult,
    LLMPublications,
)


class StubLLMProvider(ILLMProvider):
    """
    Implémentation factice de ILLMProvider pour le développement.

    generate_offer()        → extrait quelques données basiques par regex simple.
    generate_publications() → génère des textes templates avec les données de l'offre.
    health_check()          → retourne toujours True.
    """

    async def generate_offer(
        self,
        business_name: str,
        category: str,
        city: str,
        description: str,
    ) -> LLMOfferResult:
        """
        Extraction basique par heuristique (pas d'IA).
        Suffisant pour tester les endpoints de bout en bout.
        """
        import re

        # Extraction du prix
        price_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:dt|tnd|dinars?)\b", description, re.IGNORECASE)
        price = float(price_match.group(1).replace(",", ".")) if price_match else None

        # Extraction du discount
        discount = None
        if re.search(r"2\s*achet[ée]es?\s*,?\s*1\s*offerte?", description, re.IGNORECASE):
            discount = "2 achetées, 1 offerte"
        elif pct := re.search(r"(\d+)\s*%", description):
            discount = f"{pct.group(1)}%"

        # Titre = première phrase
        title = description.split(".")[0].strip()[:100] or "Nouvelle promotion"

        return LLMOfferResult(
            title=title,
            products=[title],
            price=price,
            discount=discount,
            start_date=None,
            end_date=None,
            conditions=[],
        )

    async def generate_publications(
        self,
        business_name: str,
        city: str,
        offer: LLMOfferResult,
    ) -> LLMPublications:
        """Génère des textes templates multilingues cohérents avec l'offre."""
        price_str = f" • {offer.price} TND" if offer.price is not None else ""
        discount_str = f" | {offer.discount}" if offer.discount else ""

        return LLMPublications(
            fr=(
                f"🎉 Offre spéciale chez {business_name} !\n\n"
                f"{offer.title}{discount_str}\n\n"
                f"📍 {city}{price_str}\n"
                f"Venez nous rendre visite !\n\n"
                f"#BonPlan #CommerceLocal #Tunisie"
            ),
            ar=(
                f"🎉 عرض خاص في {business_name} !\n\n"
                f"{offer.title}{discount_str}\n\n"
                f"📍 {city}{price_str}\n"
                f"مرحبا بكم !\n\n"
                f"#عروض #تونس"
            ),
            derja=(
                f"🎉 Offre spéciale 3and {business_name} !\n\n"
                f"{offer.title}{discount_str}\n\n"
                f"📍 {city}{price_str}\n"
                f"Mar7ba bikom !\n\n"
                f"#BonPlan #Tounes"
            ),
        )

    async def health_check(self) -> bool:
        return True
