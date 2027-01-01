"""
Gestionnaires d'exceptions HTTP pour FastAPI.

Ces handlers capturent les exceptions domaine et les traduisent
en réponses HTTP JSON avec le code de statut approprié.

Sans ces handlers, FastAPI retournerait une erreur 500 générique
pour toute exception non-HTTP — ce qui est incorrect et peu informatif.

Traduction appliquée :
    NotFoundError          → 404 Not Found
    ValidationError        → 422 Unprocessable Entity
    ConflictError          → 409 Conflict
    ExternalServiceError   → 502 Bad Gateway
    AppException (base)    → 400 Bad Request
    Exception (inattendue) → 500 Internal Server Error

Sécurité : les erreurs 500 n'exposent pas les détails internes
(stack trace, noms de fichiers) — seul un message générique est retourné.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AppException,
    ConflictError,
    ExternalServiceError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)


# ── Format de réponse d'erreur ─────────────────────────────────────────────────
# Toutes les erreurs retournent un JSON avec la même structure :
# { "error": "...", "detail": "..." }
# Cela facilite la gestion côté frontend.


def _error_response(status_code: int, error: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "detail": detail},
    )


# ── Handlers individuels ──────────────────────────────────────────────────────


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    """404 — ressource introuvable."""
    logger.info("NotFound — %s", exc.message)
    return _error_response(404, "not_found", exc.message)


async def validation_error_handler(
    request: Request, exc: ValidationError
) -> JSONResponse:
    """422 — données invalides selon les règles métier."""
    logger.info("ValidationError — field=%s msg=%s", exc.field, exc.message)
    return _error_response(422, "validation_error", exc.message)


async def conflict_error_handler(
    request: Request, exc: ConflictError
) -> JSONResponse:
    """409 — opération impossible en raison de l'état actuel."""
    logger.info("ConflictError — %s", exc.message)
    return _error_response(409, "conflict", exc.message)


async def external_service_error_handler(
    request: Request, exc: ExternalServiceError,
) -> JSONResponse:
    """502 — le service externe (LLM) n'a pas répondu correctement."""
    logger.error("ExternalServiceError — service=%s detail=%s", exc.service, exc.detail)
    return _error_response(502, "external_service_error", exc.message)


async def app_exception_handler(
    request: Request, exc: AppException
) -> JSONResponse:
    """400 — exception applicative générique non couverte ci-dessus."""
    logger.warning("AppException — %s", exc.message)
    return _error_response(400, "application_error", exc.message)


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """
    500 — exception inattendue.
    On logue le détail complet en interne mais on n'expose
    aucune information technique dans la réponse.
    """
    logger.exception("Unhandled exception on %s %s", request.method, request.url)
    return _error_response(
        500,
        "internal_server_error",
        "Une erreur interne est survenue. Veuillez réessayer.",
    )


# ── Fonction d'enregistrement ─────────────────────────────────────────────────


def register_exception_handlers(app: FastAPI) -> None:
    """
    Enregistre tous les handlers sur l'instance FastAPI.

    Appelé dans create_app() de main.py.
    L'ordre d'enregistrement est du plus spécifique au plus général :
    les sous-classes sont enregistrées avant leurs classes parentes.
    """
    app.add_exception_handler(NotFoundError, not_found_handler)          # type: ignore[arg-type]
    app.add_exception_handler(ValidationError, validation_error_handler) # type: ignore[arg-type]
    app.add_exception_handler(ConflictError, conflict_error_handler)     # type: ignore[arg-type]
    app.add_exception_handler(ExternalServiceError, external_service_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(AppException, app_exception_handler)       # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)    # type: ignore[arg-type]
