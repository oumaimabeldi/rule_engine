"""
Endpoints Client Files
======================
Gestion des dossiers clients dans le moteur d'évaluation.

Endpoints :
    POST /api/v1/client-files/from-crm  → Ingestion depuis le CRM
    GET  /api/v1/client-files/{id}      → Récupérer un dossier
    GET  /api/v1/client-files            → Lister les dossiers
"""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.client_file import ClientFile, ClientFileSource, ClientFileLabel
from app.schemas.client_file import (
    ClientFileFromCRMRequest,
    ClientFileFromCRMResponse,
    ClientFileConflictResponse,
)

router = APIRouter(tags=["Client Files"])


# ============================================================
# POST /client-files/from-crm
# ============================================================
@router.post(
    "/client-files/from-crm",
    response_model=ClientFileFromCRMResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {
            "model": ClientFileConflictResponse,
            "description": "Le client_external_id existe déjà en base",
        },
        422: {"description": "Champs manquants ou invalides dans le payload"},
    },
    summary="Ingestion d'un dossier client depuis le CRM Bourse des Crédits",
    description="""
    **Endpoint d'ingestion depuis le CRM interne Bourse des Crédits.**

    Le CRM pousse un dossier complet (105 champs obligatoires) vers
    le moteur d'évaluation IA. Ce dossier est enregistré avec le label
    initial **PENDING** en attendant la décision finale du conseiller.

    Le moteur n'effectue PAS le scoring automatiquement à la réception.
    Le conseiller doit explicitement lancer l'évaluation via
    `POST /api/v1/ai/evaluate-full`.

    ### Flux complet d'un dossier
    1. Le CRM envoie le dossier via cet endpoint
    2. Le dossier est stocké avec `label = "PENDING"` et `source = "REAL"`
    3. Le conseiller ouvre le dossier dans l'interface
    4. Le conseiller lance l'évaluation IA
    5. Le conseiller confirme ou conteste la recommandation

    ### Règles de validation
    - Tous les 105 champs sont **obligatoires** (strict B2B)
    - Le `client_external_id` doit être **unique** (clé d'idempotence)
    - Si un dossier avec le même ID existe déjà → **409 Conflict**

    ### Champs calculés
    Les champs comme `taeap`, `rav`, `total_amount_to_buyback` doivent
    être envoyés à 0.0 par le CRM. Ils seront recalculés par le pipeline
    CALCULATION lors de l'évaluation.
    """,
)
def create_client_file_from_crm(
    payload: ClientFileFromCRMRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Ingest un dossier client venant du CRM."""

    # 1. Vérifier l'unicité du client_external_id
    existing = db.query(ClientFile).filter(
        ClientFile.client_external_id == payload.client_external_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "detail": (
                    f"Un dossier avec l'identifiant externe "
                    f"'{payload.client_external_id}' existe déjà dans le moteur."
                ),
                "existing_id": existing.id,
                "existing_label": existing.label.value,
                "client_external_id": payload.client_external_id,
            },
        )

    # 2. Construire le dict des 105 champs métier (tout sauf client_external_id)
    data_dict = payload.model_dump(exclude={"client_external_id"})

    # 3. Convertir les sous-modèles Pydantic (credits_list, bank_accounts)
    #    en dicts purs pour stockage JSON
    if "credits_list" in data_dict:
        data_dict["credits_list"] = [
            credit if isinstance(credit, dict) else credit.model_dump()
            for credit in data_dict["credits_list"]
        ]
    if "bank_accounts" in data_dict:
        data_dict["bank_accounts"] = [
            account if isinstance(account, dict) else account.model_dump()
            for account in data_dict["bank_accounts"]
        ]

    # 4. Créer le ClientFile en BDD
    client_file = ClientFile(
        client_external_id=payload.client_external_id,
        source=ClientFileSource.REAL,
        label=ClientFileLabel.PENDING,
        label_motif="Dossier reçu du CRM Bourse des Crédits — en attente de décision finale",
        processed=False,
        data=data_dict,
    )

    db.add(client_file)
    db.commit()
    db.refresh(client_file)

    return ClientFileFromCRMResponse(
        id=client_file.id,
        client_external_id=client_file.client_external_id,
        label=client_file.label.value,
        label_motif=client_file.label_motif,
        source=client_file.source.value,
        message=f"Dossier {payload.client_external_id} ingéré avec succès. ID interne: {client_file.id}",
    )


# ============================================================
# GET /client-files/{id} — Détail d'un dossier
# ============================================================
@router.get(
    "/client-files/{client_file_id}",
    summary="Récupérer un dossier client par son ID interne",
)
def get_client_file(
    client_file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retourne les informations complètes d'un dossier."""
    cf = db.query(ClientFile).filter(ClientFile.id == client_file_id).first()

    if not cf:
        raise HTTPException(
            status_code=404,
            detail=f"Dossier ID {client_file_id} introuvable",
        )

    return {
        "id": cf.id,
        "client_external_id": cf.client_external_id,
        "source": cf.source.value,
        "label": cf.label.value,
        "label_motif": cf.label_motif,
        "processed": cf.processed,
        "data": cf.data,
        "created_at": cf.created_at,
        "updated_at": cf.updated_at,
    }


# ============================================================
# GET /client-files — Lister les dossiers
# ============================================================
@router.get(
    "/client-files",
    summary="Lister les dossiers avec filtres optionnels",
)
def list_client_files(
    source: Optional[str] = Query(default=None, description="SYNTHETIC | REAL"),
    label: Optional[str] = Query(default=None, description="ACCEPTED | PENDING | REJECTED"),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Liste les dossiers avec pagination et filtres."""
    query = db.query(ClientFile)

    if source:
        try:
            query = query.filter(ClientFile.source == ClientFileSource(source))
        except ValueError:
            raise HTTPException(400, f"source invalide : {source}")

    if label:
        try:
            query = query.filter(ClientFile.label == ClientFileLabel(label))
        except ValueError:
            raise HTTPException(400, f"label invalide : {label}")

    total = query.count()
    items = (
        query.order_by(ClientFile.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "id": cf.id,
                "client_external_id": cf.client_external_id,
                "source": cf.source.value,
                "label": cf.label.value,
                "label_motif": cf.label_motif,
                "processed": cf.processed,
                "created_at": cf.created_at,
            }
            for cf in items
        ],
    }