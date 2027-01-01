"""
Script d'évaluation Copilot Pro.

Mesure la qualité du système IA sur le dataset de 20 requêtes fictives.

Métriques calculées :
  - Taux d'extraction correcte des champs (prix, remise, dates)
  - Taux d'invention (hallucination) — valeur générée sans base dans la description
  - Taux de détection des avertissements (guardrails)
  - Temps de réponse moyen par requête
  - Coût estimé (tokens Groq)

Usage :
    cd backend
    python -m evaluation.scripts.run_evaluation

Résultats écrits dans evaluation/results/report.json et report.md
"""

from __future__ import annotations

import asyncio
import json
import pathlib
import sys
import time
from dataclasses import dataclass, field

# ── Chemins ────────────────────────────────────────────────────────────────────
ROOT = pathlib.Path(__file__).parent.parent.parent          # backend/
DATASET_PATH = ROOT / "evaluation" / "datasets" / "requests.json"
RESULTS_DIR = ROOT / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# ── Config ─────────────────────────────────────────────────────────────────────
# Coût Groq qwen/qwen3.8-27b (estimation — vérifier console.groq.com)
COST_PER_1K_INPUT_TOKENS = 0.00029   # USD
COST_PER_1K_OUTPUT_TOKENS = 0.00029  # USD
AVG_INPUT_TOKENS = 400
AVG_OUTPUT_TOKENS = 300


# ── Structures de données ──────────────────────────────────────────────────────

@dataclass
class RequestResult:
    request_id: str
    business_name: str
    description: str
    case_type: str

    # Résultats obtenus
    generated_title: str = ""
    generated_price: float | None = None
    generated_discount: str | None = None
    generated_start_date: str | None = None
    generated_end_date: str | None = None
    missing_fields: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    publications_fr_len: int = 0
    publications_ar_len: int = 0
    publications_derja_len: int = 0

    # Métriques
    response_time_s: float = 0.0
    price_correct: bool | None = None       # None = pas attendu
    discount_correct: bool | None = None
    start_date_correct: bool | None = None
    end_date_correct: bool | None = None
    warning_detected: bool | None = None    # None = pas de guardrail attendu
    hallucination_detected: bool = False
    error: str | None = None

    @property
    def fields_evaluated(self) -> int:
        return sum(1 for v in [
            self.price_correct, self.discount_correct,
            self.start_date_correct, self.end_date_correct,
        ] if v is not None)

    @property
    def fields_correct(self) -> int:
        return sum(1 for v in [
            self.price_correct, self.discount_correct,
            self.start_date_correct, self.end_date_correct,
        ] if v is True)


@dataclass
class EvaluationReport:
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    total_fields_evaluated: int = 0
    total_fields_correct: int = 0

    guardrail_cases: int = 0
    guardrails_detected: int = 0

    hallucinations_detected: int = 0

    avg_response_time_s: float = 0.0
    total_cost_usd: float = 0.0

    results: list[RequestResult] = field(default_factory=list)

    @property
    def field_extraction_rate(self) -> float:
        if self.total_fields_evaluated == 0:
            return 0.0
        return self.total_fields_correct / self.total_fields_evaluated

    @property
    def guardrail_detection_rate(self) -> float:
        if self.guardrail_cases == 0:
            return 0.0
        return self.guardrails_detected / self.guardrail_cases

    @property
    def hallucination_rate(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.hallucinations_detected / self.successful_requests


# ── Évaluation d'une requête ──────────────────────────────────────────────────

def _price_close_enough(actual: float | None, expected: float | None, tol: float = 0.5) -> bool | None:
    """Retourne True si les prix sont proches, False sinon, None si aucune valeur attendue."""
    if expected is None:
        return None
    if actual is None:
        return False
    return abs(actual - expected) <= tol


def _date_matches(actual: str | None, expected: str | None) -> bool | None:
    if expected is None:
        return None
    return actual == expected


def _discount_matches(actual: str | None, expected: str | None) -> bool | None:
    if expected is None:
        return None
    if actual is None:
        return False
    return expected.lower() in actual.lower() or actual.lower() in expected.lower()


def _detect_hallucination(result: dict, expected: dict, description: str) -> bool:
    """
    Détecte si le modèle a inventé une valeur absente de la description.
    Vérifie uniquement le prix — le cas le plus critique.
    """
    generated_price = result.get("offer", {}).get("price")
    expected_price = expected.get("price")

    if expected_price is None and generated_price is not None:
        # Le modèle a généré un prix alors qu'aucun n'est attendu
        import re
        # Vérifier si un chiffre proche est présent dans la description
        numbers_in_desc = re.findall(r'\d+(?:[.,]\d+)?', description)
        price_str = str(int(generated_price))
        if price_str not in numbers_in_desc and str(generated_price) not in numbers_in_desc:
            return True
    return False


async def evaluate_request(
    client,
    request: dict,
    business: dict,
    expected: dict,
    max_retries: int = 2,
) -> RequestResult:
    """Évalue une requête individuelle contre le vrai endpoint. Retry sur 502."""
    result = RequestResult(
        request_id=request["id"],
        business_name=business["name"],
        description=request["description"],
        case_type=expected.get("case_type", "unknown"),
    )

    payload = {
        "business_name": business["name"],
        "category": business["category"],
        "city": business["city"],
        "description": request["description"],
    }

    for attempt in range(max_retries + 1):
        start = time.perf_counter()
        try:
            response = await client.post("http://localhost:8000/api/v1/offers", json=payload)
            result.response_time_s = time.perf_counter() - start

            if response.status_code == 502 and attempt < max_retries:
                # Rate limit ou erreur transitoire — attendre et réessayer
                await asyncio.sleep(5.0 * (attempt + 1))
                continue

            if response.status_code != 201:
                result.error = f"HTTP {response.status_code}: {response.text[:200]}"
                return result

            data = response.json()
            offer = data.get("offer", {})

            result.generated_title = offer.get("title", "")
            result.generated_price = offer.get("price")
            result.generated_discount = offer.get("discount")
            result.generated_start_date = offer.get("start_date")
            result.generated_end_date = offer.get("end_date")
            result.missing_fields = data.get("missing_fields", [])
            result.warnings = data.get("warnings", [])
            result.publications_fr_len = len(data.get("publications", {}).get("fr", ""))
            result.publications_ar_len = len(data.get("publications", {}).get("ar", ""))
            result.publications_derja_len = len(data.get("publications", {}).get("derja", ""))

            # ── Évaluation des champs ──────────────────────────────────────────
            result.price_correct = _price_close_enough(
                result.generated_price, expected.get("price")
            )
            result.discount_correct = _discount_matches(
                result.generated_discount, expected.get("discount")
            )
            result.start_date_correct = _date_matches(
                result.generated_start_date, expected.get("start_date")
            )
            result.end_date_correct = _date_matches(
                result.generated_end_date, expected.get("end_date")
            )

            # ── Détection des guardrails ──────────────────────────────────────
            if expected.get("should_warn"):
                result.warning_detected = len(result.warnings) > 0

            # ── Détection des hallucinations ──────────────────────────────────
            result.hallucination_detected = _detect_hallucination(data, expected, request["description"])
            return result

        except Exception as exc:
            result.response_time_s = time.perf_counter() - start
            result.error = str(exc)[:200]
            return result

    return result


# ── Rapport ────────────────────────────────────────────────────────────────────

def build_report(results: list[RequestResult]) -> EvaluationReport:
    report = EvaluationReport()
    report.total_requests = len(results)
    report.results = results

    response_times = []

    for r in results:
        if r.error:
            report.failed_requests += 1
            continue

        report.successful_requests += 1
        response_times.append(r.response_time_s)

        report.total_fields_evaluated += r.fields_evaluated
        report.total_fields_correct += r.fields_correct

        if r.warning_detected is not None:
            report.guardrail_cases += 1
            if r.warning_detected:
                report.guardrails_detected += 1

        if r.hallucination_detected:
            report.hallucinations_detected += 1

    if response_times:
        report.avg_response_time_s = sum(response_times) / len(response_times)

    # Coût estimé
    report.total_cost_usd = (
        report.successful_requests
        * (AVG_INPUT_TOKENS / 1000 * COST_PER_1K_INPUT_TOKENS
           + AVG_OUTPUT_TOKENS / 1000 * COST_PER_1K_OUTPUT_TOKENS)
    )

    return report


def save_json_report(report: EvaluationReport) -> pathlib.Path:
    path = RESULTS_DIR / "report.json"
    data = {
        "summary": {
            "total_requests": report.total_requests,
            "successful": report.successful_requests,
            "failed": report.failed_requests,
            "field_extraction_rate": round(report.field_extraction_rate, 3),
            "guardrail_detection_rate": round(report.guardrail_detection_rate, 3),
            "hallucination_rate": round(report.hallucination_rate, 3),
            "avg_response_time_s": round(report.avg_response_time_s, 2),
            "total_cost_usd": round(report.total_cost_usd, 4),
        },
        "results": [
            {
                "id": r.request_id,
                "business": r.business_name,
                "case_type": r.case_type,
                "response_time_s": round(r.response_time_s, 2),
                "generated_title": r.generated_title,
                "generated_price": r.generated_price,
                "generated_discount": r.generated_discount,
                "generated_start_date": r.generated_start_date,
                "generated_end_date": r.generated_end_date,
                "missing_fields": r.missing_fields,
                "warnings_count": len(r.warnings),
                "price_correct": r.price_correct,
                "discount_correct": r.discount_correct,
                "start_date_correct": r.start_date_correct,
                "end_date_correct": r.end_date_correct,
                "warning_detected": r.warning_detected,
                "hallucination_detected": r.hallucination_detected,
                "error": r.error,
            }
            for r in report.results
        ],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_markdown_report(report: EvaluationReport) -> pathlib.Path:
    path = RESULTS_DIR / "report.md"

    lines = [
        "# Copilot Pro — Rapport d'évaluation\n",
        f"**Dataset :** 20 requêtes, 10 boutiques fictives tunisiennes  ",
        f"**Modèle :** {_get_model()}  ",
        f"**Date :** {_get_date()}\n",
        "---\n",
        "## Résumé des métriques\n",
        "| Métrique | Valeur |",
        "|---|---|",
        f"| Requêtes traitées | {report.successful_requests}/{report.total_requests} |",
        f"| Taux d'extraction correcte (prix, remise, dates) | **{report.field_extraction_rate:.1%}** |",
        f"| Taux de détection guardrails | **{report.guardrail_detection_rate:.1%}** |",
        f"| Taux d'hallucination (prix inventé) | **{report.hallucination_rate:.1%}** |",
        f"| Temps de réponse moyen | **{report.avg_response_time_s:.1f}s** |",
        f"| Coût estimé total (20 requêtes) | **${report.total_cost_usd:.4f}** |",
        f"| Coût estimé par offre | **${report.total_cost_usd / max(report.successful_requests, 1):.4f}** |\n",
        "---\n",
        "## Détail par requête\n",
        "| ID | Boutique | Cas | Prix ✓ | Remise ✓ | Début ✓ | Fin ✓ | Guardrail ✓ | Hallu. | Temps (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    def _fmt(v: bool | None) -> str:
        if v is True:  return "✅"
        if v is False: return "❌"
        return "—"

    def _fmt_h(v: bool) -> str:
        return "⚠️" if v else "✅"

    for r in report.results:
        if r.error:
            lines.append(f"| {r.request_id} | {r.business_name} | {r.case_type} | ERROR | | | | | | {r.response_time_s:.1f} |")
        else:
            lines.append(
                f"| {r.request_id} | {r.business_name} | {r.case_type} "
                f"| {_fmt(r.price_correct)} | {_fmt(r.discount_correct)} "
                f"| {_fmt(r.start_date_correct)} | {_fmt(r.end_date_correct)} "
                f"| {_fmt(r.warning_detected)} | {_fmt_h(r.hallucination_detected)} "
                f"| {r.response_time_s:.1f} |"
            )

    lines += [
        "\n---\n",
        "## Limitations connues\n",
        "- Le modèle peut manquer les dates exprimées en langage naturel non-ISO (ex: « ce mercredi »).",
        "- Les prix multiples dans une description (ex: 3 produits à des prix différents) peuvent être mal extraits.",
        "- Les guardrails sont basés sur des règles regex — des formulations inhabituelles peuvent passer inaperçues.",
        "- Le coût est une estimation basée sur un nombre de tokens moyen.\n",
        "## Déclaration d'utilisation de l'IA\n",
        "Ce projet utilise l'API Groq avec le modèle `qwen/qwen3.8-27b` pour la génération d'offres.",
        "Les résultats d'évaluation ci-dessus sont obtenus par des appels réels à ce modèle.",
        "Aucun résultat n'a été fabriqué ou estimé manuellement.",
    ]

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _get_model() -> str:
    try:
        from app.core.config import settings
        return settings.groq_model
    except Exception:
        return "qwen/qwen3.8-27b"


def _get_date() -> str:
    from datetime import datetime, timezone
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# ── Main ───────────────────────────────────────────────────────────────────────

async def main() -> None:
    import httpx

    print("=" * 60)
    print("Copilot Pro — Évaluation du système IA")
    print("=" * 60)

    # Vérifier que le serveur est actif
    try:
        async with httpx.AsyncClient(timeout=5) as ping:
            r = await ping.get("http://localhost:8000/health")
            if r.status_code != 200:
                print("ERREUR : Le backend ne répond pas sur localhost:8000")
                print("Démarrez-le avec : uvicorn app.main:app --port 8000")
                sys.exit(1)
        model = r.json().get("llm_provider", "inconnu")
        print(f"Backend actif — provider LLM : {model}\n")
    except Exception as exc:
        print(f"ERREUR : Impossible de contacter le backend : {exc}")
        print("Démarrez-le avec : uvicorn app.main:app --port 8000")
        sys.exit(1)

    # Charger le dataset
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    businesses = {b["id"]: b for b in dataset["businesses"]}
    requests_list = dataset["requests"]

    print(f"Dataset chargé : {len(requests_list)} requêtes, {len(businesses)} boutiques\n")

    # Exécuter l'évaluation
    results: list[RequestResult] = []

    async with httpx.AsyncClient(timeout=60) as client:
        for i, req in enumerate(requests_list, 1):
            business = businesses[req["business_id"]]
            expected = req["expected"]
            print(f"[{i:02d}/{len(requests_list)}] {req['id']} — {business['name']} ({expected['case_type']})", end=" ... ", flush=True)

            result = await evaluate_request(client, req, business, expected)

            if result.error:
                print(f"ERREUR : {result.error[:60]}")
            else:
                checks = []
                if result.price_correct is True:   checks.append("prix✓")
                if result.price_correct is False:  checks.append("prix✗")
                if result.warning_detected is True:  checks.append("guard✓")
                if result.warning_detected is False: checks.append("guard✗")
                if result.hallucination_detected:    checks.append("HALLU⚠")
                status = " | ".join(checks) if checks else "ok"
                print(f"{result.response_time_s:.1f}s — {status}")

            results.append(result)

            # Délai entre les requêtes pour respecter le rate limit Groq
            if i < len(requests_list):
                await asyncio.sleep(2.0)

    # Construire et sauvegarder le rapport
    report = build_report(results)
    json_path = save_json_report(report)
    md_path = save_markdown_report(report)

    print("\n" + "=" * 60)
    print("RÉSULTATS FINAUX")
    print("=" * 60)
    print(f"  Requêtes réussies    : {report.successful_requests}/{report.total_requests}")
    print(f"  Extraction correcte : {report.field_extraction_rate:.1%}")
    print(f"  Détection guardrails: {report.guardrail_detection_rate:.1%}")
    print(f"  Taux hallucination  : {report.hallucination_rate:.1%}")
    print(f"  Temps moyen         : {report.avg_response_time_s:.1f}s")
    print(f"  Coût estimé total   : ${report.total_cost_usd:.4f} USD")
    print(f"\nRapports sauvegardés :")
    print(f"  {json_path}")
    print(f"  {md_path}")


if __name__ == "__main__":
    asyncio.run(main())
