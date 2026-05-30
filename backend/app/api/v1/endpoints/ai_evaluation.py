"""
Endpoint Evaluation Hybride
===========================
POST /ai/evaluate-full  → Pipeline complet (regles + IA + SHAP)
POST /ai/confirm-decision → Confirmer la decision IA (met a jour label)
"""
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.client_file import ClientFile, ClientFileLabel
from app.models.advisor_feedback import (
    AdvisorFeedback, OverrideType, AdvisorDecision,
)
from app.schemas.ai_evaluation import (
    EvaluateByIdRequest,
    EvaluateFullResponse,
    ConfirmDecisionRequest,
    ConfirmDecisionResponse,
)
from app.services.ai_evaluation_service import AIEvaluationService

router = APIRouter(tags=["AI Evaluation"])


# ============================================================
# POST /ai/evaluate-full
# ============================================================
@router.post(
    "/ai/evaluate-full",
    response_model=EvaluateFullResponse,
    summary="Pipeline complet : regles + XGBoost + SHAP + anomalies",
    description="""
    Architecture C Hybride :

    1. VALIDATION rules    → bloque si donnees invalides
    2. CALCULATION rules   → enrichit le dossier (RAV, TAEAP, ...)
    3. ELIGIBILITY rules   → bloque si non-conforme HCSF
    4. XGBoost + SHAP      → score 0-100 + explications
    5. ANOMALY rules       → detecte les incoherences (warnings)
    6. SCORING rules       → ajuste le score (bonus/malus)
    7. Decision finale     → ACCEPTED / PENDING / REJECTED

    Retourne une recommandation complete pour le conseiller.
    """,
)
def evaluate_full(
    request: EvaluateByIdRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Evaluation complete d'un dossier client."""

    # 1 — Recuperer le dossier
    file = db.query(ClientFile).filter(
        ClientFile.id == request.client_file_id,
    ).first()

    if not file:
        raise HTTPException(
            status_code=404,
            detail=f"Dossier ID {request.client_file_id} introuvable",
        )

    # 2 — Recuperer le label deja stocke (pour info)
    label_in_db = None
    if file.label is not None:
        label_in_db = (
            file.label.value
            if hasattr(file.label, "value")
            else str(file.label)
        ).replace("ClientFileLabel.", "")

    # 3 — Lancer le pipeline d'evaluation
    try:
        service = AIEvaluationService(db)
        result = service.evaluate(
            client_data    = dict(file.data),
            client_file_id = file.id,
            label_in_db    = label_in_db,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur evaluation : {str(e)}",
        )


# ============================================================
# POST /ai/confirm-decision
# ============================================================
@router.post(
    "/ai/confirm-decision",
    response_model=ConfirmDecisionResponse,
    summary="Confirmer la decision IA (met a jour le label du dossier)",
    description="""
    Quand le conseiller est d'accord avec la decision IA, il la confirme.

    Effet :
    1. Met a jour ClientFile.label avec la decision confirmee
    2. Cree un AdvisorFeedback type CONFIRM (tracabilite)
    3. Le dossier devient disponible pour le retrain

    Si le conseiller n'est PAS d'accord, il doit utiliser
    /advisor-feedbacks avec un override (POSITIVE/NEGATIVE).
    """,
)
def confirm_decision(
    request: ConfirmDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Confirme la decision IA → met a jour le label en BDD."""

    # 1 — Recuperer le dossier
    file = db.query(ClientFile).filter(
        ClientFile.id == request.client_file_id,
    ).first()

    if not file:
        raise HTTPException(
            status_code=404,
            detail=f"Dossier ID {request.client_file_id} introuvable",
        )

    # 2 — Validation de la decision
    decision_upper = request.confirmed_decision.upper().strip()
    if decision_upper not in ["ACCEPTED", "PENDING", "REJECTED"]:
        raise HTTPException(
            status_code=400,
            detail=f"Decision invalide : {decision_upper}",
        )

    # 3 — Map vers l'enum
    label_map = {
        "ACCEPTED": ClientFileLabel.ACCEPTED,
        "PENDING":  ClientFileLabel.PENDING,
        "REJECTED": ClientFileLabel.REJECTED,
    }
    advisor_decision_map = {
        "ACCEPTED": AdvisorDecision.ACCEPTED,
        "PENDING":  AdvisorDecision.PENDING,
        "REJECTED": AdvisorDecision.REJECTED,
    }

    # 4 — Mettre a jour le label
    old_label = file.label
    file.label = label_map[decision_upper]

    # 5 — Creer le feedback de confirmation (tracabilite)
    feedback = AdvisorFeedback(
        client_file_id  = file.id,
        advisor_id      = current_user.id,
        model_score     = 0,
        model_decision  = AdvisorDecision[decision_upper],
        model_top_features = [],
        triggered_rules    = [],
        advisor_decision   = advisor_decision_map[decision_upper],
        advisor_reason     = request.advisor_comment or (
            f"Decision IA confirmee par {current_user.email}"
        ),
        override_type      = OverrideType.CONFIRM,
        override_context   = dict(file.data),
        model_version      = "v1.0",
        is_reliable        = True,
        used_for_training  = False,
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)

    print(
        f"  [CONFIRM] Dossier #{file.id} : "
        f"{old_label} -> {decision_upper} "
        f"(by {current_user.email})"
    )

    return {
        "status":         "success",
        "client_file_id": file.id,
        "new_label":      decision_upper,
        "feedback_id":    feedback.id,
        "message":        f"Decision {decision_upper} enregistree avec succes",
    }