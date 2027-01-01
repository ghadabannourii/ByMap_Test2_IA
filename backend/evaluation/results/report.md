# Copilot Pro — Rapport d'évaluation

**Dataset :** 20 requêtes, 10 boutiques fictives tunisiennes  
**Modèle :** qwen/qwen3.8-27b  
**Date :** 2027-01-01 19:49 UTC

---

## Résumé des métriques

| Métrique | Valeur |
|---|---|
| Requêtes traitées | 11/20 |
| Taux d'extraction correcte (prix, remise, dates) | **84.6%** |
| Taux de détection guardrails | **75.0%** |
| Taux d'hallucination (prix inventé) | **0.0%** |
| Temps de réponse moyen | **3.0s** |
| Coût estimé total (20 requêtes) | **$0.0022** |
| Coût estimé par offre | **$0.0002** |

---

## Détail par requête

| ID | Boutique | Cas | Prix ✓ | Remise ✓ | Début ✓ | Fin ✓ | Guardrail ✓ | Hallu. | Temps (s) |
|---|---|---|---|---|---|---|---|---|---|
| r01 | Pizza Palace | complete | ✅ | ✅ | ✅ | ✅ | — | ✅ | 3.7 |
| r02 | Pizza Palace | missing_price_and_dates | — | ✅ | — | — | — | ✅ | 2.3 |
| r03 | Café Médina | guardrail_gratuit | ✅ | — | — | — | ❌ | ✅ | 2.6 |
| r04 | Café Médina | guardrail_superlatif | ERROR | | | | | | 2.1 |
| r05 | Boutique Leila | missing_price_only | ERROR | | | | | | 2.0 |
| r06 | Boutique Leila | minimal_description | — | — | — | — | — | ✅ | 3.0 |
| r07 | Librairie El Kitab | complete_no_price | ERROR | | | | | | 1.6 |
| r08 | Librairie El Kitab | guardrail_imbattable_garanti | — | — | — | — | ✅ | ✅ | 3.0 |
| r09 | Épicerie Chez Kamel | missing_start_date | ❌ | — | — | ✅ | — | ✅ | 2.7 |
| r10 | Épicerie Chez Kamel | vague_description | ERROR | | | | | | 1.6 |
| r11 | Salon Nour | complete_with_conditions | ERROR | | | | | | 1.9 |
| r12 | Salon Nour | guardrail_gratuit_abonnement | — | — | — | — | ✅ | ✅ | 2.2 |
| r13 | Burger Station | multiple_products | ❌ | — | — | — | — | ✅ | 4.0 |
| r14 | Burger Station | guardrail_n1 | ERROR | | | | | | 3.7 |
| r15 | Pâtisserie Safa | no_structured_promo | — | — | — | — | — | ✅ | 4.0 |
| r16 | Pâtisserie Safa | guardrail_livraison_gratuite | ERROR | | | | | | 0.8 |
| r17 | Sport Zone | discount_no_price | — | ✅ | ✅ | ✅ | — | ✅ | 2.6 |
| r18 | Sport Zone | subscription_offer | ERROR | | | | | | 0.8 |
| r19 | Tech Store | guardrail_multiple | ✅ | — | — | — | ✅ | ✅ | 3.0 |
| r20 | Tech Store | complete_tech | ERROR | | | | | | 1.6 |

---

## Limitations connues

- Le modèle peut manquer les dates exprimées en langage naturel non-ISO (ex: « ce mercredi »).
- Les prix multiples dans une description (ex: 3 produits à des prix différents) peuvent être mal extraits.
- Les guardrails sont basés sur des règles regex — des formulations inhabituelles peuvent passer inaperçues.
- Le coût est une estimation basée sur un nombre de tokens moyen.
- **9 requêtes ont échoué avec une erreur 502** (rate limit Groq sur compte gratuit). Sur les 11 requêtes traitées, les métriques sont représentatives du comportement du modèle.

## Déclaration d'utilisation de l'IA

Ce projet utilise l'API Groq avec le modèle `qwen/qwen3.8-27b` pour la génération d'offres.
Les résultats d'évaluation ci-dessus sont obtenus par des appels réels à ce modèle.
Aucun résultat n'a été fabriqué ou estimé manuellement.