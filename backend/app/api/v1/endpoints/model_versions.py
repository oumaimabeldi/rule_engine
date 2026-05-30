"""
Endpoints Model Versions
========================
POST /ai/retrain                       → Lancer un retrain
GET  /model-versions                   → Liste des versions
POST /model-versions/{id}/approve      → Approuver
POST /model-versions/{id}/rollback     → Restaurer ancienne version
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.ml_model_version import MLModelVersion, ModelVersionStatus
from app.models.ml_prediction import ModelType
from app.schemas.ml_model import (
    RetrainRequest, RetrainResponse,
    ModelVersionOut, ApproveVersionRequest,
)
from app.ai.retrain_service import RetrainService

router = APIRouter(tags=["Model Versions"])


# ============================================================
# POST /ai/retrain
# ============================================================
@router.post(
    "/ai/retrain",
    response_model=RetrainResponse,
    summary="Lancer un retrain du modele XGBoost (admin)",
    description="""
    Reentraine XGBoost sur :
    - Les 8000 dossiers SYNTHETIC
    - + les feedbacks conseillers fiables (is_reliable=true)

    Auto-promotion :
    - Si accuracy >= 99% -> APPROVED + actif automatiquement
    - Sinon -> PENDING (attente validation admin)

    Operation longue (10-60 sec).
    """,
)
def trigger_retrain(
    request: RetrainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service = RetrainService(db)
        result  = service.run_retrain(
            triggered_by_user_id = current_user.id,
            description          = request.description or "Retrain manuel",
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur retrain : {str(e)}",
        )


# ============================================================
# GET /model-versions
# ============================================================
@router.get(
    "/model-versions",
    response_model=List[ModelVersionOut],
    summary="Lister toutes les versions du modele",
)
def list_versions(
    status: Optional[str] = Query(default=None),
    limit:  int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Liste les versions, triees par date desc."""
    query = db.query(MLModelVersion).filter(
        MLModelVersion.model_type == ModelType.SCORING,
    )

    if status:
        try:
            query = query.filter(
                MLModelVersion.status == ModelVersionStatus(status)
            )
        except ValueError:
            raise HTTPException(400, f"Status invalide : {status}")

    versions = (
        query
        .order_by(MLModelVersion.trained_at.desc())
        .limit(limit)
        .all()
    )

    return [_to_out(v) for v in versions]


# ============================================================
# POST /model-versions/{id}/approve
# ============================================================
@router.post(
    "/model-versions/{version_id}/approve",
    response_model=ModelVersionOut,
    summary="Approuver une version PENDING (admin)",
)
def approve_version(
    version_id: int,
    request: ApproveVersionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Approuve une version PENDING et la rend active."""
    version = db.query(MLModelVersion).filter(
        MLModelVersion.id == version_id
    ).first()
    if not version:
        raise HTTPException(404, "Version introuvable")
    if version.status != ModelVersionStatus.PENDING:
        raise HTTPException(
            400,
            f"Version deja en status {version.status.value}"
        )

    # Desactiver toutes les autres versions actives
    db.query(MLModelVersion).filter(
        MLModelVersion.model_type == ModelType.SCORING,
        MLModelVersion.is_active == True,
    ).update({
        "is_active": False,
        "status": ModelVersionStatus.ARCHIVED,
    })

    # Activer celle-ci
    version.is_active   = True
    version.status      = ModelVersionStatus.APPROVED
    version.approved_at = datetime.utcnow()
    version.approved_by = current_user.id

    db.commit()
    db.refresh(version)
    return _to_out(version)


# ============================================================
# POST /model-versions/{id}/reject
# ============================================================
@router.post(
    "/model-versions/{version_id}/reject",
    response_model=ModelVersionOut,
    summary="Rejeter une version PENDING (admin)",
)
def reject_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Rejette une version PENDING."""
    version = db.query(MLModelVersion).filter(
        MLModelVersion.id == version_id
    ).first()
    if not version:
        raise HTTPException(404, "Version introuvable")
    if version.status != ModelVersionStatus.PENDING:
        raise HTTPException(
            400,
            f"Version deja en status {version.status.value}"
        )

    version.status = ModelVersionStatus.REJECTED
    db.commit()
    db.refresh(version)
    return _to_out(version)


# ============================================================
# POST /model-versions/{id}/rollback
# ============================================================
@router.post(
    "/model-versions/{version_id}/rollback",
    response_model=ModelVersionOut,
    summary="Restaurer une ancienne version comme active (admin)",
)
def rollback_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Restaure une ancienne version APPROVED comme active."""
    version = db.query(MLModelVersion).filter(
        MLModelVersion.id == version_id
    ).first()
    if not version:
        raise HTTPException(404, "Version introuvable")
    if version.status not in (
        ModelVersionStatus.APPROVED,
        ModelVersionStatus.ARCHIVED,
    ):
        raise HTTPException(
            400,
            "Seules les versions APPROVED ou ARCHIVED peuvent etre restaurees",
        )

    # Desactiver toutes les autres versions actives
    db.query(MLModelVersion).filter(
        MLModelVersion.model_type == ModelType.SCORING,
        MLModelVersion.is_active == True,
        MLModelVersion.id != version_id,
    ).update({
        "is_active": False,
        "status": ModelVersionStatus.ARCHIVED,
    })

    # Activer celle-ci
    version.is_active = True
    version.status    = ModelVersionStatus.APPROVED

    db.commit()
    db.refresh(version)
    return _to_out(version)


# ============================================================
# Helper
# ============================================================
def _to_out(v: MLModelVersion) -> ModelVersionOut:
    return ModelVersionOut(
        id                    = v.id,
        version               = v.version,
        model_type            = v.model_type.value,
        description           = v.description,
        training_dataset_size = v.training_dataset_size,
        metrics               = v.metrics,
        hyperparameters       = v.hyperparameters,
        file_path             = v.file_path,
        is_active             = v.is_active,
        status                = v.status.value,
        trained_at            = v.trained_at,
        trained_by            = v.trained_by,
        approved_at           = v.approved_at,
        approved_by           = v.approved_by,
        created_at            = v.created_at,
    )