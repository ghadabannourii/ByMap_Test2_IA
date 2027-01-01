# Copilot Pro — Backend FastAPI

> Assistant IA de génération d'offres promotionnelles pour commerçants tunisiens.
> Projet de sélection ByMap — IA-02.

---

## Présentation

Copilot Pro permet à un commerçant de décrire une promotion en langage naturel et d'obtenir automatiquement :

- Une **offre structurée** (titre, produits, prix, remise, dates, conditions)
- Trois **publications prêtes à partager** (français, arabe, Derja tunisien)
- La liste des **champs manquants** à compléter
- Les **avertissements** de contenu potentiellement trompeur

Le commerçant garde le contrôle total : il révise, modifie et approuve explicitement avant toute publication.

---

## Fonctionnalités

| Fonctionnalité | Description |
|---|---|
| Génération IA | Extraction structurée depuis une description naturelle |
| Multilingue | Publications FR / AR (RTL) / Derja tunisien |
| Guardrails | Détection superlatifs, "gratuit" ambigu, contradictions de dates |
| Workflow | Statuts : `draft` → `pending_review` → `approved` |
| Persistance | SQLite (dev) — architecture compatible PostgreSQL |
| Tests | 134 tests Pytest (93 unitaires + 41 intégration) |

---

## Stack technique

| Composant | Technologie |
|---|---|
| Framework | FastAPI 0.170+ |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy 2 (async) |
| Base de données | SQLite + aiosqlite (dev) |
| Migrations | Alembic |
| LLM | Groq API — `qwen/qwen3.8-27b` |
| Client HTTP | HTTPX (async) |
| Tests | Pytest + pytest-asyncio |
| Python | 3.14 |

---

## Architecture

Le backend suit les principes de la **Clean Architecture** en quatre couches isolées :

```
Présentation (FastAPI)
      ↓  Pydantic schemas, routers, exception handlers
Application (Use Cases)
      ↓  DTOs, ILLMProvider, IOfferRepository
Domaine (Règles métier)
      ↓  Entités, Enums, Exceptions — zéro dépendance externe
Infrastructure (SQLAlchemy, Groq)
         Modèles SQL, repositories, providers LLM
```

### Arborescence

```
backend/
├── app/
│   ├── main.py                          # Entrée FastAPI
│   ├── core/
│   │   ├── config.py                    # Settings (pydantic-settings)
│   │   ├── exceptions.py                # Hiérarchie d'exceptions
│   │   └── logging.py                   # Configuration logging
│   ├── domain/
│   │   ├── entities/offer.py            # Entités métier (Offer, GeneratedOffer…)
│   │   ├── enums/offer_status.py        # Machine d'états OfferStatus
│   │   ├── exceptions/                  # Exceptions domaine
│   │   └── repositories/               # Interface IOfferRepository (ABC)
│   ├── application/
│   │   ├── dto/offer_dto.py             # DTOs entrée/sortie
│   │   ├── interfaces/llm_provider.py   # Interface ILLMProvider (ABC)
│   │   └── use_cases/                   # generate, update, approve, get
│   ├── infrastructure/
│   │   ├── database/                    # SQLAlchemy, session, modèles
│   │   ├── repositories/               # SQLAlchemyOfferRepository
│   │   └── ai/
│   │       ├── providers/              # GroqProvider, OllamaProvider, StubLLMProvider
│   │       └── prompts/                # Fichiers texte versionnés
│   └── presentation/
│       ├── api/v1/routers/             # Endpoints FastAPI
│       ├── api/v1/schemas/             # Schémas Pydantic HTTP
│       ├── dependencies/               # Injection de dépendances
│       └── exception_handlers/         # Traduction domaine → HTTP
├── tests/
│   ├── unit/                           # Tests unitaires (93)
│   └── integration/                    # Tests d'intégration (41)
├── evaluation/
│   ├── datasets/requests.json          # 20 requêtes, 10 boutiques
│   ├── scripts/run_evaluation.py       # Script de mesure
│   └── results/                        # Rapports générés
├── alembic/                            # Migrations versionnées
├── .env.example                        # Template de configuration
└── requirements.txt
```

---

## Installation

### Prérequis

- Python 3.10+
- Une clé API Groq (gratuite sur [console.groq.com](https://console.groq.com))

### Étapes

```bash
# 1. Cloner le dépôt
git clone https://github.com/ghadabannourii/ByMap_Test2_IA.git
cd ByMap_Test2_IA/backend

# 2. Créer l'environnement virtuel
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer l'environnement
cp .env.example .env
# Éditer .env et renseigner GROQ_API_KEY
```

---

## Configuration

Copier `.env.example` en `.env` et remplir les valeurs :

```env
APP_ENV=development
APP_DEBUG=true

DATABASE_URL=sqlite+aiosqlite:///./copilot_pro.db

# Fournisseur LLM : groq | ollama | stub
LLM_PROVIDER=groq

GROQ_API_KEY=gsk_...
GROQ_MODEL=qwen/qwen3.8-27b
GROQ_TIMEOUT=30

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

| Variable | Valeurs possibles | Description |
|---|---|---|
| `LLM_PROVIDER` | `groq` \| `ollama` \| `stub` | Moteur IA actif |
| `GROQ_API_KEY` | `gsk_...` | Clé API Groq (ne jamais commiter) |
| `GROQ_MODEL` | `qwen/qwen3.8-27b` | Modèle disponible sur votre compte |
| `DATABASE_URL` | SQLite ou PostgreSQL | URL de connexion SQLAlchemy async |

---

## Démarrage

### Backend seul

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### Frontend + Backend

**Terminal 1 — Backend :**
```bash
cd backend
.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

**Terminal 2 — Frontend :**
```bash
cd frontend
bun run dev
```

Le frontend sera disponible sur `http://localhost:3000`.  
L'API sera disponible sur `http://localhost:8000`.

---

## API

Documentation interactive : `http://localhost:8000/docs`

### Endpoints

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/health` | Statut du serveur |
| `POST` | `/api/v1/offers` | Générer une offre via l'IA |
| `GET` | `/api/v1/offers` | Lister les offres (paginé, filtrable) |
| `GET` | `/api/v1/offers/{id}` | Récupérer une offre par ID |
| `PATCH` | `/api/v1/offers/{id}` | Modifier une offre (patch partiel) |
| `POST` | `/api/v1/offers/{id}/approve` | Approuver une offre |

### Exemple de requête

```bash
curl -X POST http://localhost:8000/api/v1/offers \
  -H "Content-Type: application/json" \
  -d '{
    "business_name": "Pizza House",
    "category": "Pizzeria",
    "city": "Tunis",
    "description": "Pizza thon 12 DT, 2 achetées 1 offerte ce week-end."
  }'
```

### Exemple de réponse (201 Created)

```json
{
  "id": "offre-abc123",
  "status": "pending_review",
  "business": { "business_name": "Pizza House", "category": "Pizzeria", "city": "Tunis" },
  "offer": {
    "title": "Pizza thon : 2 achetées, 1 offerte",
    "products": ["Pizza thon"],
    "price": 12.0,
    "discount": "2 achetées, 1 offerte",
    "start_date": null,
    "end_date": null,
    "conditions": []
  },
  "publications": {
    "fr": "🍕 Offre spéciale chez Pizza House !...",
    "ar": "🍕 عرض خاص في بيتزا هاوس !...",
    "derja": "🍕 Offre spéciale 3and Pizza House !..."
  },
  "missing_fields": ["date_debut", "date_fin"],
  "warnings": [],
  "history": [{ "label": "Offre générée par l'IA", "date": "2027-01-01T..." }]
}
```

### Codes HTTP

| Code | Signification |
|---|---|
| `201` | Offre créée |
| `200` | Succès |
| `400` | Erreur applicative |
| `404` | Offre introuvable |
| `409` | Conflit (ex : approbation impossible) |
| `422` | Données invalides |
| `502` | Erreur du service LLM |

---

## Tests

```bash
cd backend

# Suite complète
python -m pytest

# Tests unitaires uniquement
python -m pytest tests/unit/ -v

# Tests d'intégration uniquement
python -m pytest tests/integration/ -v
```

### Résultats

```
134 passed in 2.45s
  - 93 tests unitaires  (domaine, guardrails, parsers LLM, machine d'états)
  - 41 tests d'intégration (5 endpoints REST, codes HTTP, persistance)
```

Les tests d'intégration utilisent une base SQLite en mémoire et le `StubLLMProvider` — aucun appel réseau.

---

## Évaluation

```bash
cd backend

# Démarrer le backend d'abord
uvicorn app.main:app --port 8000

# Dans un autre terminal
python -m evaluation.scripts.run_evaluation
```

### Résultats réels (11/20 requêtes — rate limit Groq compte gratuit)

| Métrique | Valeur |
|---|---|
| Requêtes traitées | 11/20 |
| Extraction correcte (prix, remise, dates) | **84.6%** |
| Détection guardrails | **75.0%** |
| Taux d'hallucination | **0.0%** |
| Temps de réponse moyen | **3.0s** |
| Coût estimé par offre | **$0.0002** |

Rapport complet : `evaluation/results/report.md`

---

## Décisions architecturales

### Pourquoi Clean Architecture ?

La couche domaine (entités, règles) est indépendante de FastAPI et SQLAlchemy. On peut changer la base de données ou le framework HTTP sans modifier une règle métier.

### Pourquoi HTTPX plutôt que le SDK Groq ?

Le SDK officiel ajoute une dépendance lourde. Groq expose une API REST standard compatible OpenAI. HTTPX offre un contrôle complet sur les timeouts et la gestion d'erreurs.

### Pourquoi des prompts dans des fichiers texte ?

Un prompt est un artefact qui évolue indépendamment du code. Le versionner dans Git permet de tracer les régressions et de revenir sur une version stable.

### Pourquoi SQLite + Alembic ?

SQLite est suffisant en développement et élimine les dépendances externes. L'URL de connexion dans `.env` et les migrations Alembic permettent de passer à PostgreSQL en production sans modifier le code.

---

## Limitations

- Le modèle peut manquer les dates en langage naturel non-ISO (« ce mercredi »).
- Les prix multiples dans une description (3 produits à des prix différents) peuvent être mal extraits.
- Les guardrails regex peuvent manquer des formulations inhabituelles.
- Le compte Groq gratuit est soumis à un rate limit qui limite l'évaluation en série.
- Pas d'authentification dans cette version (hors scope IA-02).

---

## Déclaration d'utilisation de l'IA

Ce projet utilise :
- **Groq API** (`qwen/qwen3.8-27b`) pour la génération d'offres et de publications.
- **Kiro IDE** (assistant IA) pour la conception de l'architecture et l'implémentation guidée.

Tous les résultats d'évaluation sont obtenus par des appels réels au modèle. Aucun résultat n'a été fabriqué.
