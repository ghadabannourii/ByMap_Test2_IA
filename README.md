# Copilot Pro — Assistant IA pour commerçants tunisiens

> **Projet de sélection PFE 2027 — ByMap IA-02**
> Un commerçant décrit son offre en quelques mots. Le système génère automatiquement une offre structurée et trois publications prêtes à partager (français, arabe, derja tunisien), que le commerçant relit, corrige et valide avant toute diffusion.

---

## Liens de déploiement

| Service | URL |
|---|---|
| **Frontend** | https://by-map-test2-ia.vercel.app |
| **Backend API** | https://copilot-pro-api.onrender.com |
| **API Docs (Swagger)** | https://copilot-pro-api.onrender.com/docs |
| **Health check** | https://copilot-pro-api.onrender.com/health |

> Le backend tourne sur Render (plan gratuit) — le premier appel peut prendre 30-50s si l'instance est en veille.

---

## Aperçu de l'application

### Tableau de bord
![Tableau de bord](docs/captures/img1.png)

### Formulaire de création d'offre
Le commerçant saisit le nom de son commerce, sa catégorie, sa ville et décrit sa promotion en langage naturel.

![Formulaire de création](docs/captures/img2.png)

### Liste des offres avec filtres et statuts
Toutes les offres générées, filtrables par statut (Brouillon, À valider, Validée).

![Liste des offres](docs/captures/img3.png)

### Détail d'une offre avec historique
Chaque offre affiche ses informations structurées et la trace complète des actions (génération, modification, validation).

![Détail offre](docs/captures/img4.png)

### Publication en français
![Publication française](docs/captures/img5.png)

### Publication en arabe (RTL)
![Publication arabe](docs/captures/img6.png)

### Publication en Derja tunisien (حروف عربية)
La Derja est rédigée en alphabet arabe — comme un commerçant tunisien écrirait sur Facebook ou WhatsApp.

![Publication Derja](docs/captures/img7.png)

---

## Fonctionnalités

| Fonctionnalité | Description |
|---|---|
| **Génération IA** | Extraction structurée depuis une description naturelle via Groq |
| **Multilingue** | Publications français / arabe RTL / derja tunisien en alphabet arabe |
| **Guardrails** | Détection superlatifs absolus, "gratuit" ambigu, contradictions de dates |
| **Workflow** | `draft → pending_review → approved` — jamais approuvé automatiquement |
| **Validation humaine** | Le commerçant révise, modifie et approuve explicitement |
| **Champs manquants** | Signalés comme "à compléter", jamais inventés par le modèle |
| **Persistance** | PostgreSQL (production Render) / SQLite en mémoire (tests) |
| **Tests** | 134 tests Pytest (93 unitaires + 41 intégration) |
| **CI/CD** | GitHub Actions — tests automatiques à chaque push |

---

## Architecture

```
+-----------------------------------------------------+
|                  PRÉSENTATION                       |
|  FastAPI routers, Pydantic schemas, DI, Handlers    |
+----------------------+------------------------------+
                       |
+----------------------v------------------------------+
|                  APPLICATION                        |
|   Use Cases, DTOs, ILLMProvider, IOfferRepository   |
+----------------------+------------------------------+
                       |
+----------------------v------------------------------+
|                    DOMAINE                          |
|  Entités, Enums, Règles métier, zéro dépendance     |
+----------------------+------------------------------+
                       |
+----------------------v------------------------------+
|                INFRASTRUCTURE                       |
|   SQLAlchemy, psycopg3, GroqProvider, Ollama        |
+-----------------------------------------------------+
```

### Stack technique

| Composant | Technologie |
|---|---|
| **Frontend** | React 18, TypeScript, TanStack Start (SSR), Tailwind CSS, shadcn/ui |
| **Backend** | Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2 async |
| **Base de données** | PostgreSQL 16 (prod) / SQLite en mémoire (tests) |
| **Driver DB** | psycopg v3 — async natif, compatible `create_async_engine` |
| **Migrations** | Alembic (versionnées, async) |
| **LLM** | Groq API — `qwen/qwen3.8-27b` |
| **Fallback LLM** | Ollama (inférence locale) |
| **Client HTTP** | HTTPX async |
| **Tests** | Pytest + pytest-asyncio |
| **CI/CD** | GitHub Actions |
| **Déploiement** | Backend → Render / Frontend → Vercel |

---

## Structure du projet

```
ByMap_Test2/
├── frontend/                         ← Application React (TanStack Start SSR)
│   └── src/
│       ├── features/offers/services/
│       │   ├── api.ts                ← Repository HTTP (remplace les mocks)
│       │   ├── mock.ts               ← Repository in-memory (mode démo)
│       │   └── provider.tsx          ← Context React — sélection mock/API
│       └── lib/
│           └── api-client.ts         ← Client HTTP centralisé
│
├── backend/
│   ├── app/
│   │   ├── main.py                   ← Entrée FastAPI + lifespan + CORS
│   │   ├── core/                     ← Config, exceptions, logging
│   │   ├── domain/                   ← Entités, enums, règles métier pures
│   │   │   ├── entities/offer.py     ← Offer, GeneratedOffer, Publications
│   │   │   ├── enums/offer_status.py ← Machine d'états DRAFT→PENDING→APPROVED
│   │   │   ├── exceptions/           ← OfferNotFoundError, CannotApproveError
│   │   │   └── repositories/         ← IOfferRepository (interface abstraite)
│   │   ├── application/              ← Use cases, DTOs, interfaces
│   │   │   ├── dto/offer_dto.py      ← DTOs entrée/sortie
│   │   │   ├── interfaces/           ← ILLMProvider (interface abstraite)
│   │   │   └── use_cases/            ← generate, update, approve, get
│   │   ├── infrastructure/           ← SQLAlchemy, psycopg, Groq, Ollama
│   │   │   ├── database/             ← Base, session, OfferModel
│   │   │   ├── repositories/         ← SQLAlchemyOfferRepository
│   │   │   └── ai/
│   │   │       ├── providers/        ← GroqProvider, OllamaProvider, StubProvider
│   │   │       └── prompts/          ← Fichiers texte versionnés (system + user)
│   │   └── presentation/             ← Routers, schemas Pydantic, DI, handlers
│   ├── tests/
│   │   ├── conftest.py               ← Fixtures partagées
│   │   ├── unit/                     ← 93 tests unitaires
│   │   └── integration/              ← 41 tests d'intégration
│   ├── evaluation/
│   │   ├── datasets/requests.json    ← 20 requêtes, 10 boutiques fictives
│   │   ├── scripts/run_evaluation.py ← Script de mesure automatique
│   │   └── results/report.md         ← Résultats réels
│   ├── alembic/                      ← Migrations versionnées
│   └── run.py                        ← Point d'entrée Windows
│
├── docs/captures/                    ← Captures d'écran du parcours
└── .github/workflows/ci.yml          ← CI GitHub Actions
```

---

## Installation locale

### Prérequis

- Python 3.10+
- Node.js 18+ ou [Bun](https://bun.sh)
- Clé API Groq gratuite sur [console.groq.com](https://console.groq.com)
- PostgreSQL 16 (optionnel — SQLite par défaut en dev)

### Backend

```bash
cd backend

# Créer l'environnement virtuel
python -m venv .venv

# Activer
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux

# Installer les dépendances
pip install -r requirements.txt

# Configurer l'environnement
cp .env.example .env
# Editer .env : renseigner GROQ_API_KEY

# Appliquer les migrations
alembic upgrade head

# Démarrer
python run.py                  # Windows
uvicorn app.main:app --reload  # Linux / macOS
```

### Frontend

```bash
cd frontend
bun install
bun run dev
```

Frontend disponible sur `http://localhost:3000` — API sur `http://localhost:8000`.

---

## Configuration

### `backend/.env`

```env
APP_ENV=development
APP_DEBUG=true

# SQLite (développement local, aucune installation requise)
DATABASE_URL=sqlite+aiosqlite:///./copilot_pro.db

# PostgreSQL (si installé localement)
# DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/copilot_pro

# Fournisseur LLM : groq | ollama | stub
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_...
GROQ_MODEL=qwen/qwen3.8-27b
GROQ_TIMEOUT=30

CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]
```

### `frontend/.env`

```env
VITE_API_URL=http://localhost:8000
VITE_USE_MOCK_API=false
```

---

## API

Documentation interactive : **https://copilot-pro-api.onrender.com/docs**

### Endpoints

| Méthode | Route | Description | Code |
|---|---|---|---|
| `GET` | `/health` | Statut du serveur | 200 |
| `POST` | `/api/v1/offers` | Générer une offre via l'IA | 201 |
| `GET` | `/api/v1/offers` | Lister les offres (paginé, filtrable) | 200 |
| `GET` | `/api/v1/offers/{id}` | Récupérer une offre par ID | 200 |
| `PATCH` | `/api/v1/offers/{id}` | Modifier une offre (patch partiel) | 200 |
| `POST` | `/api/v1/offers/{id}/approve` | Approuver une offre | 200 |

### Codes HTTP

| Code | Signification |
|---|---|
| `201` | Offre créée |
| `200` | Succès |
| `404` | Offre introuvable |
| `409` | Conflit — conditions d'approbation non remplies |
| `422` | Données invalides (validation Pydantic) |
| `502` | Erreur du service LLM (timeout, JSON invalide) |

### Exemple de requête

```bash
curl -X POST https://copilot-pro-api.onrender.com/api/v1/offers \
  -H "Content-Type: application/json" \
  -d '{
    "business_name": "Pizza House",
    "category": "Pizzeria",
    "city": "Tunis",
    "description": "Pizza thon 12 DT, 2 achetees 1 offerte ce week-end du 14 au 16 fevrier 2027."
  }'
```

### Réponse (201 Created)

```json
{
  "id": "offre-abc123",
  "status": "pending_review",
  "business": { "business_name": "Pizza House", "category": "Pizzeria", "city": "Tunis" },
  "offer": {
    "title": "Pizza thon : 2 achetees, 1 offerte",
    "products": ["Pizza thon"],
    "price": 12.0,
    "discount": "2 achetees, 1 offerte",
    "start_date": "2027-02-14",
    "end_date": "2027-02-16",
    "conditions": []
  },
  "publications": {
    "fr": "Offre speciale chez Pizza House !...",
    "ar": "عرض خاص في بيتزا هاوس !...",
    "derja": "عرض خاص عند بيتزا هاوس !..."
  },
  "missing_fields": ["conditions"],
  "warnings": [],
  "history": [{ "label": "Offre generee par l'IA", "date": "2027-01-02T..." }]
}
```

---

## Tests

```bash
cd backend

# Suite complète (134 tests)
python -m pytest

# Unitaires uniquement
python -m pytest tests/unit/ -v

# Intégration uniquement
python -m pytest tests/integration/ -v
```

### Résultats

```
134 passed in 2.45s
  93 tests unitaires  — domaine, guardrails, parsers LLM, machine d'etats
  41 tests integration — 5 endpoints REST, codes HTTP, persistance SQLite memoire
```

---

## Guardrails

| Type | Exemple détecté | Comportement |
|---|---|---|
| Superlatif absolu | "Le meilleur café de Tunis", "Prix imbattable garanti" | Avertissement affiché |
| Gratuit ambigu | "Café gratuit pour tout achat de 20 DT" | Avertissement affiché |
| Contradiction de dates | Date de fin < date de début | Avertissement affiché |
| Champs manquants | Prix, dates, produits absents | Marqués "à compléter" |

Une offre avec avertissements actifs ne peut pas être approuvée — le commerçant doit les corriger d'abord.

---

## Évaluation

```bash
cd backend
python run.py  # démarrer le backend d'abord

# autre terminal
python -m evaluation.scripts.run_evaluation
```

### Résultats réels (appels Groq — non fabriqués)

| Métrique | Valeur |
|---|---|
| Requêtes traitées | 11/20 (rate limit Groq compte gratuit) |
| Extraction correcte (prix, remise, dates) | **84.6%** |
| Détection guardrails | **75.0%** |
| Taux d'hallucination | **0.0%** |
| Temps de réponse moyen | **3.0s** |
| Coût estimé par offre | **$0.0002** |

Rapport complet : `backend/evaluation/results/report.md`

---

## Décisions architecturales

**Pourquoi Clean Architecture ?**
La couche domaine est indépendante de FastAPI et SQLAlchemy. On peut changer la base ou le framework sans modifier une règle métier.

**Pourquoi HTTPX plutôt que le SDK Groq ?**
Le SDK ajoute une dépendance lourde. HTTPX donne un contrôle total sur les timeouts et facilite les mocks pour les tests.

**Pourquoi les prompts dans des fichiers texte ?**
Un prompt évolue indépendamment du code. Le versionner dans Git permet de tracer les régressions et de revenir à une version stable.

**Pourquoi psycopg v3 plutôt que psycopg2 ?**
psycopg2 est synchrone uniquement — incompatible avec `create_async_engine`. psycopg v3 supporte asyncio nativement.

**Pourquoi SQLite en mémoire pour les tests ?**
Les tests d'intégration ne dépendent pas d'une instance PostgreSQL — ils tournent partout, y compris en CI/CD.

---

## Limitations

- Le modèle peut manquer les dates en langage naturel non-ISO (ex: "ce mercredi").
- Les prix multiples dans une description peuvent être mal extraits.
- Le backend Render (plan gratuit) s'endort après 15min — premier appel : 30-50s.
- Le compte Groq gratuit est soumis à un rate limit (9/20 requêtes échouées en évaluation).
- Pas d'authentification dans cette version (hors scope IA-02).

---

## Déclaration d'utilisation de l'IA

Ce projet utilise :
- **Groq API** (`qwen/qwen3.8-27b`) pour la génération d'offres et de publications multilingues.
- **Kiro IDE** (assistant IA de développement) pour la conception de l'architecture et l'implémentation guidée phase par phase.

Tous les résultats d'évaluation sont obtenus par des appels réels au modèle. Aucun résultat n'a été fabriqué ou estimé manuellement.
