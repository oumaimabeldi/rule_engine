"""
Endpoints MLOps
===============
POST /mlops/run-all  → Lance XGBoost retrain + Rule Learning
GET  /mlops/status   → Etat global du systeme MLOps
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.schemas.ml_model import (
    MLOpsRunRequest, MLOpsRunResponse,
    MLOpsStatusResponse,
)
from app.ai.mlops_orchestrator import MLOpsOrchestrator
from app.services.scheduler import mlops_scheduler

router = APIRouter(tags=["MLOps"])


# ============================================================
# POST /mlops/run-all
# ============================================================
@router.post(
    "/mlops/run-all",
    response_model=MLOpsRunResponse,
    summary="Lancer le pipeline MLOps complet (admin)",
    description="""
    Lance en sequence :
    1. Retrain XGBoost (sur dossiers + feedbacks fiables)
    2. Rule Learning POSITIVE (Decision Tree + LLM)
    3. Rule Learning NEGATIVE (Decision Tree + LLM)

    Operation longue : 30-120 secondes selon le volume.

    Si l'un des sous-pipelines echoue, les autres continuent.
    """,
)
def run_mlops(
    request: MLOpsRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Lance les 2 retrains (admin seulement)."""
    try:
        orchestrator = MLOpsOrchestrator(db)
        result = orchestrator.run_full_mlops(
            triggered_by_user_id        = current_user.id,
            description                 = request.description,
            run_xgboost                 = request.run_xgboost,
            run_rule_learning           = request.run_rule_learning,
            rule_learning_min_confidence= request.rule_learning_min_confidence,
            rule_learning_min_support   = request.rule_learning_min_support,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur MLOps : {str(e)}",
        )


# ============================================================
# GET /mlops/status
# ============================================================
@router.get(
    "/mlops/status",
    response_model=MLOpsStatusResponse,
    summary="Statut global du systeme MLOps",
    description="""
    Retourne un snapshot complet :
    - Modele XGBoost actuellement actif
    - Versions en attente d'approbation
    - Suggestions de regles en attente
    - Feedbacks non utilises pour le training

    Utile pour le dashboard admin.
    """,
)
def get_mlops_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Etat global pour le dashboard."""
    orchestrator = MLOpsOrchestrator(db)
    return orchestrator.get_mlops_status()





# ============================================================
# GET /mlops/scheduler/jobs
# ============================================================
@router.get(
    "/mlops/scheduler/jobs",
    summary="Liste des jobs programmes du scheduler",
    description="Retourne les jobs cron MLOps configures et leur prochaine execution.",
)
def list_scheduler_jobs(
    current_user: User = Depends(get_current_user),
):
    """Liste les jobs cron actuellement programmes."""
    return {
        "jobs":     mlops_scheduler.get_jobs_info(),
        "running":  mlops_scheduler.scheduler.running,
    }
