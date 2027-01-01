"""
Router FastAPI pour les endpoints offres.

Endpoints exposés :
    POST   /api/v1/offers                  → générer une offre via l'IA
    GET    /api/v1/offers                  → lister les offres (paginé, filtrable)
    GET    /api/v1/offers/{offer_id}       → récupérer une offre par ID
    PATCH  /api/v1/offers/{offer_id}       → modifier une offre
    POST   /api/v1/offers/{offer_id}/approve → approuver une offre

Règles de design appliquées :
- Aucune logique métier dans les routes : tout délègue aux use cases.
- Les routes convertissent Request → DTO d'entrée, DTO de sortie → Response.
- Les codes HTTP respectent les conventions REST :
    201 Created   pour la création
    200 OK        pour les lectures et modifications
    409 Conflict  pour une approbation impossible (géré par handler)
    404 Not Found pour un ID inexistant (géré par handler)
- responses={} dans les décorateurs documente les erreurs dans Swagger.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query, status

from app.application.dto.offer_dto import GenerateOfferInputDTO, UpdateOfferInputDTO
from app.domain.enums.offer_status import OfferStatus
from app.presentation.api.v1.schemas.offer_schemas import (
    ErrorResponse,
    GenerateOfferRequest,
    OfferRecordResponse,
    OffersListResponse,
    UpdateOfferRequest,
    offer_dto_to_response,
    offers_list_dto_to_response,
)
from app.presentation.dependencies.providers import (
    ApproveUseCaseDep,
    GenerateUseCaseDep,
    GetOfferByIdUseCaseDep,
    GetOffersUseCaseDep,
    UpdateUseCaseDep,
)

router = APIRouter(
    prefix="/offers",
    tags=["Offres"],
)

# ── Réponses d'erreur communes (documentées dans Swagger) ─────────────────────
_COMMON_ERRORS = {
    400: {"model": ErrorResponse, "description": "Requête invalide"},
    422: {"model": ErrorResponse, "description": "Données métier invalides"},
    500: {"model": ErrorResponse, "description": "Erreur interne"},
}


# ── POST /offers ──────────────────────────────────────────────────────────────

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=OfferRecordResponse,
    summary="Générer une offre via l'IA",
    description=(
        "Soumet la description promotionnelle du commerçant au modèle IA. "
        "Retourne une offre structurée avec publications FR/AR/Derja, "
        "les champs manquants et les avertissements détectés. "
        "**L'offre démarre toujours en statut `pending_review`** — "
        "le commerçant doit valider explicitement."
    ),
    responses={
        **_COMMON_ERRORS,
        502: {"model": ErrorResponse, "description": "Le service IA est indisponible"},
    },
)
async def generate_offer(
    body: GenerateOfferRequest,
    use_case: GenerateUseCaseDep,
) -> OfferRecordResponse:
    input_dto = GenerateOfferInputDTO(
        business_name=body.business_name,
        category=body.category,
        city=body.city,
        description=body.description,
    )
    result = await use_case.execute(input_dto)
    return offer_dto_to_response(result)


# ── GET /offers ───────────────────────────────────────────────────────────────

@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=OffersListResponse,
    summary="Lister les offres",
    description=(
        "Retourne la liste paginée des offres, triées par date de création "
        "décroissante. Filtrable par statut."
    ),
    responses=_COMMON_ERRORS,
)
async def list_offers(
    use_case: GetOffersUseCaseDep,
    status_filter: Optional[str] = Query(
        None,
        alias="status",
        description="Filtrer par statut : `draft`, `pending_review`, `approved`.",
    ),
    limit: int = Query(20, ge=1, le=100, description="Nombre d'offres par page."),
    offset: int = Query(0, ge=0, description="Décalage pour la pagination."),
) -> OffersListResponse:
    offer_status: Optional[OfferStatus] = None
    if status_filter is not None:
        offer_status = OfferStatus(status_filter)

    result = await use_case.execute(
        status=offer_status,
        limit=limit,
        offset=offset,
    )
    return offers_list_dto_to_response(result)


# ── GET /offers/{offer_id} ────────────────────────────────────────────────────

@router.get(
    "/{offer_id}",
    status_code=status.HTTP_200_OK,
    response_model=OfferRecordResponse,
    summary="Récupérer une offre par ID",
    responses={
        **_COMMON_ERRORS,
        404: {"model": ErrorResponse, "description": "Offre introuvable"},
    },
)
async def get_offer(
    offer_id: str,
    use_case: GetOfferByIdUseCaseDep,
) -> OfferRecordResponse:
    result = await use_case.execute(offer_id)
    return offer_dto_to_response(result)


# ── PATCH /offers/{offer_id} ──────────────────────────────────────────────────

@router.patch(
    "/{offer_id}",
    status_code=status.HTTP_200_OK,
    response_model=OfferRecordResponse,
    summary="Modifier une offre",
    description=(
        "Applique un patch partiel sur une offre existante. "
        "Seuls les champs fournis dans le corps sont mis à jour. "
        "Si l'offre était `approved`, elle repasse automatiquement en "
        "`pending_review` après modification."
    ),
    responses={
        **_COMMON_ERRORS,
        404: {"model": ErrorResponse, "description": "Offre introuvable"},
    },
)
async def update_offer(
    offer_id: str,
    body: UpdateOfferRequest,
    use_case: UpdateUseCaseDep,
) -> OfferRecordResponse:
    input_dto = UpdateOfferInputDTO(
        title=body.title,
        products=body.products,
        price=body.price,
        discount=body.discount,
        start_date=body.start_date,
        end_date=body.end_date,
        conditions=body.conditions,
        publication_fr=body.publication_fr,
        publication_ar=body.publication_ar,
        publication_derja=body.publication_derja,
    )
    result = await use_case.execute(offer_id, input_dto)
    return offer_dto_to_response(result)


# ── POST /offers/{offer_id}/approve ──────────────────────────────────────────

@router.post(
    "/{offer_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=OfferRecordResponse,
    summary="Approuver une offre",
    description=(
        "Déclenche la transition `pending_review → approved`. "
        "**Acte explicite et délibéré du commerçant** — jamais automatique. "
        "Requiert que tous les champs obligatoires soient renseignés "
        "et qu'aucun avertissement ne soit actif. "
        "Opération idempotente : approuver une offre déjà approuvée "
        "retourne l'état actuel sans erreur."
    ),
    responses={
        **_COMMON_ERRORS,
        404: {"model": ErrorResponse, "description": "Offre introuvable"},
        409: {"model": ErrorResponse, "description": "Conditions d'approbation non remplies"},
    },
)
async def approve_offer(
    offer_id: str,
    use_case: ApproveUseCaseDep,
) -> OfferRecordResponse:
    result = await use_case.execute(offer_id)
    return offer_dto_to_response(result)
