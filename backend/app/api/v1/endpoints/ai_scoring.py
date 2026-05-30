"""
Endpoints IA — Scoring XGBoost + SHAP
======================================
GET  /api/v1/ai/health       → Health check (non protege)
POST /api/v1/ai/score-by-id  → Score depuis ID BDD (conseiller)
POST /api/v1/ai/score        → Score depuis JSON CRM (conseiller)
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.client_file import ClientFile
from app.schemas.ai_score import ScoreRequest, ScoreByIdRequest, ScoreResponse
from app.services.ai_scoring_service import ai_scoring_service

router = APIRouter(tags=["AI Scoring"])


# ============================================================
# GET /ai/health — non protégé (simple check technique)
# ============================================================
@router.get(
    "/ai/health",
    summary="Health check du moteur IA",
)
def ai_health():
    """Verifie que XGBoost + SHAP sont bien charges."""
    return {
        "status":        "ok",
        "model_loaded":  ai_scoring_service.model is not None,
        "n_features":    len(ai_scoring_service.feature_names),
        "model_version": "v1.0",
        "message":       "Moteur XGBoost + SHAP operationnel",
    }


# ============================================================
# POST /ai/score-by-id — protégé (conseiller connecté)
# ============================================================
@router.post(
    "/ai/score-by-id",
    response_model=ScoreResponse,
    summary="Score un dossier existant via son ID",
    description="""
    Pour la demo et l'usage interne :
    Passer l'ID d'un dossier dans client_files.
    Le service recupere les donnees automatiquement en BDD.
    Retourne score 0-100, categorie A/B/C/D, decision SAFE/NOT_SAFE
    et explications SHAP (top 5 features +/-).
    """,
)
def score_by_id(
    request: ScoreByIdRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),   # ← protection JWT
):
    """Score un dossier depuis la BDD via son ID."""

    # 1 — Récupérer le dossier
    file = db.query(ClientFile).filter(
        ClientFile.id == request.client_file_id
    ).first()

    if not file:
        raise HTTPException(
            status_code=404,
            detail=f"Dossier ID {request.client_file_id} introuvable en BDD",
        )

    # 2 — Récupérer le label stocké (pour comparaison modèle vs règles)
    label_in_db = (
        file.label.value
        if hasattr(file.label, "value")
        else str(file.label)
    ).replace("ClientFileLabel.", "")

    # 3 — Scorer
    try:
        result = ai_scoring_service.score_file(
            client_data=dict(file.data),
            client_file_id=file.id,
            label_in_db=label_in_db,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur scoring : {str(e)}",
        )


# ============================================================
# POST /ai/score — protégé (conseiller connecté)
# ============================================================
@router.post(
    "/ai/score",
    response_model=ScoreResponse,
    summary="Score un dossier depuis un JSON CRM",
    description="""
    Pour les appels directs depuis le CRM Bourse des Credits.
    Envoyer le JSON complet du dossier client.
    Retourne score, categorie, decision SAFE/NOT_SAFE + explications SHAP.
    """,
)
def score_file(
    request: ScoreRequest,
    current_user: User = Depends(get_current_user),   # ← protection JWT
):
    """Score un dossier depuis un JSON CRM externe."""
    try:
        result = ai_scoring_service.score_file(
            client_data=request.client_data,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur scoring : {str(e)}",
        )