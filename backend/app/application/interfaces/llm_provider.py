"""
Interface abstraite du fournisseur LLM (Large Language Model).

Cette interface définit le contrat que tout fournisseur LLM doit respecter.
La couche application en dépend pour générer les offres et publications.
Les implémentations concrètes (Groq, Ollama) vivent dans l'infrastructure.

Principe d'Inversion de Dépendance appliqué :
    application/use_cases/generate_offer.py  →  ILLMProvider  (abstraction)
    infrastructure/ai/providers/groq_provider.py  →  ILLMProvider  (implémentation)
    infrastructure/ai/providers/ollama_provider.py  →  ILLMProvider  (implémentation)

Le use case ne sait jamais quel provider est actif. La sélection se fait
au niveau de la configuration (LLM_PROVIDER=groq|ollama dans .env).

Structures de données retournées :
- LLMOfferResult     → offre structurée extraite par le LLM
- LLMPublications    → trois publications multilingues générées par le LLM
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


# ── Structures de résultat LLM ────────────────────────────────────────────────
# Ces dataclasses représentent ce que le LLM retourne après parsing JSON.
# Elles sont distinctes des DTOs applicatifs et des entités domaine :
# elles encodent la réponse brute du modèle avant toute validation métier.


@dataclass
class LLMOfferResult:
    """
    Offre structurée telle que retournée par le LLM.

    Le LLM reçoit la description du commerçant et doit extraire
    ces champs. Les champs absents de la description restent None —
    le LLM ne doit JAMAIS inventer une valeur.

    Après parsing, le use case valide ces données via les entités domaine.
    """

    title: str
    products: list[str] = field(default_factory=list)
    price: Optional[float] = None
    discount: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    conditions: list[str] = field(default_factory=list)


@dataclass
class LLMPublications:
    """
    Publications promotionnelles multilingues générées par le LLM.

    fr    — texte en français standard
    ar    — texte en arabe (RTL, Unicode correct)
    derja — texte en dialecte tunisien

    Les trois publications sont cohérentes avec le LLMOfferResult associé.
    """

    fr: str
    ar: str
    derja: str


# ── Interface abstraite ───────────────────────────────────────────────────────


class ILLMProvider(ABC):
    """
    Contrat abstrait que tout fournisseur LLM doit implémenter.

    Deux méthodes obligatoires :
    1. generate_offer()       — extraction structurée depuis la description
    2. generate_publications() — rédaction des trois textes publicitaires

    Séparation en deux appels (plutôt qu'un seul) :
    - Permet de régénérer uniquement les publications sans refaire l'extraction.
    - Facilite le test unitaire de chaque responsabilité séparément.
    - Réduit le risque de réponse JSON trop volumineuse / mal parsée.
    """

    @abstractmethod
    async def generate_offer(
        self,
        business_name: str,
        category: str,
        city: str,
        description: str,
    ) -> LLMOfferResult:
        """
        Extrait une offre structurée depuis la description naturelle du commerçant.

        Le modèle doit :
        - Extraire les informations présentes dans la description.
        - Retourner None pour tout champ absent (pas d'invention).
        - Retourner un JSON valide conforme à LLMOfferResult.

        Args:
            business_name: Nom de la boutique.
            category:      Catégorie d'activité (ex: Pizzeria, Café...).
            city:          Ville de la boutique.
            description:   Description promotionnelle en langage naturel.

        Returns:
            LLMOfferResult avec les champs extraits.

        Raises:
            ExternalServiceError: Si le provider ne répond pas, timeout,
                                  JSON invalide ou réponse vide.
        """
        ...

    @abstractmethod
    async def generate_publications(
        self,
        business_name: str,
        city: str,
        offer: LLMOfferResult,
    ) -> LLMPublications:
        """
        Génère trois publications promotionnelles multilingues.

        Le modèle reçoit l'offre structurée et produit des textes
        adaptés à chaque langue : français, arabe (RTL), Derja tunisien.

        Args:
            business_name: Nom de la boutique (apparaît dans les textes).
            city:          Ville (géolocalisation dans les publications).
            offer:         Offre structurée validée, source de vérité des textes.

        Returns:
            LLMPublications avec les trois textes.

        Raises:
            ExternalServiceError: Si le provider échoue.
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Vérifie que le provider LLM est accessible et opérationnel.

        Utilisé par l'endpoint /health pour signaler l'état du service IA.

        Returns:
            True si le provider répond correctement, False sinon.
        """
        ...
