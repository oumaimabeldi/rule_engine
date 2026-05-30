"""
Endpoints Rule Learning
========================
Pipeline :
   POST   /rule-learning/run
   GET    /rule-learning/stats

Suggestions :
   GET    /rule-suggestions
   POST   /rule-suggestions/{id}/approve
   POST   /rule-suggestions/{id}/reject
"""
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.advisor_feedback import OverrideType
from app.models.rule_suggestion import (
    RuleSuggestion, SuggestionStatus,
)
from app.schemas.rule_learning import (
    RunPipelineRequest, ReviewRequest,
    PipelineRunResponse, RuleSuggestionOut,
    PipelineStatsResponse,
)
from app.ai.rule_learning.rule_learning_service import (
    RuleLearningService,
)

router = APIRouter(tags=["Rule Learning"])


# ============================================================
# POST /rule-learning/run
# ============================================================
@router.post(
    "/rule-learning/run",
    response_model=PipelineRunResponse,
    summary="Declenche le pipeline de Rule Learning (admin)",
    description="""
    Lance le pipeline complet :
    1. Charge les feedbacks conseillers
    2. Decision Tree -> extrait les patterns
    3. LLM Qwen -> formule les regles en francais
    4. Backtest -> simule l impact sur 8000 dossiers
    5. Insere les suggestions dans rule_suggestions

    Reserve aux administrateurs.
    """,
)
def run_pipeline(
    request: RunPipelineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Lance le pipeline (admin uniquement)."""
    try:
        override = OverrideType(request.override_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"override_type invalide : {request.override_type}",
        )

    try:
        service = RuleLearningService(db)
        result  = service.run_learning_pipeline(
            override_type  = override,
            min_confidence = request.min_confidence,
            min_support    = request.min_support,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur pipeline : {str(e)}",
        )


# ============================================================
# GET /rule-learning/stats
# ============================================================
@router.get(
    "/rule-learning/stats",
    response_model=PipelineStatsResponse,
    summary="Statistiques du Rule Learning Engine",
)
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Statistiques globales pour le dashboard."""
    service = RuleLearningService(db)
    return service.get_pipeline_stats()


# ============================================================
# GET /rule-suggestions
# ============================================================
@router.get(
    "/rule-suggestions",
    response_model=List[RuleSuggestionOut],
    summary="Liste les suggestions de regles",
)
def list_suggestions(
    status: Optional[str] = Query(
        default=None,
        description="Filtrer par status PENDING/APPROVED/REJECTED",
    ),
    limit:  int = Query(default=100, le=500),
    offset: int = Query(default=0,   ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Liste les suggestions avec filtre optionnel."""
    query = db.query(RuleSuggestion)

    if status:
        try:
            query = query.filter(
                RuleSuggestion.status == SuggestionStatus(status)
            )
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"status invalide : {status}",
            )

    suggestions = (
        query
        .order_by(RuleSuggestion.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return suggestions


# ============================================================
# POST /rule-suggestions/{id}/approve
# ============================================================
@router.post(
    "/rule-suggestions/{suggestion_id}/approve",
    response_model=RuleSuggestionOut,
    summary="Approuver une suggestion (admin)",
)
def approve_suggestion(
    suggestion_id: int,
    request: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Approuve une suggestion (admin uniquement)."""
    sug = db.query(RuleSuggestion).filter(
        RuleSuggestion.id == suggestion_id
    ).first()

    if not sug:
        raise HTTPException(404, "Suggestion introuvable")
    if sug.status != SuggestionStatus.PENDING:
        raise HTTPException(400, "Cette suggestion n est plus en attente")

    sug.status         = SuggestionStatus.APPROVED
    sug.reviewed_by    = current_user.id
    sug.reviewed_at    = datetime.utcnow()
    sug.review_comment = request.comment

    db.commit()
    db.refresh(sug)
    return sug


# ============================================================
# POST /rule-suggestions/{id}/reject
# ============================================================
@router.post(
    "/rule-suggestions/{suggestion_id}/reject",
    response_model=RuleSuggestionOut,
    summary="Rejeter une suggestion (admin)",
)
def reject_suggestion(
    suggestion_id: int,
    request: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Rejette une suggestion (admin uniquement)."""
    sug = db.query(RuleSuggestion).filter(
        RuleSuggestion.id == suggestion_id
    ).first()

    if not sug:
        raise HTTPException(404, "Suggestion introuvable")
    if sug.status != SuggestionStatus.PENDING:
        raise HTTPException(400, "Cette suggestion n est plus en attente")

    sug.status         = SuggestionStatus.REJECTED
    sug.reviewed_by    = current_user.id
    sug.reviewed_at    = datetime.utcnow()
    sug.review_comment = request.comment

    db.commit()
    db.refresh(sug)
    return sug