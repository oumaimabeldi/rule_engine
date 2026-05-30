"""
Endpoints Advisor Feedbacks
============================
POST /api/v1/advisor-feedbacks  → Créer un feedback (avec analyse LLM)
GET  /api/v1/advisor-feedbacks  → Lister les feedbacks (admin)
"""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.client_file import ClientFile
from app.models.advisor_feedback import (
    AdvisorFeedback, OverrideType, AdvisorDecision,
)
from app.schemas.advisor_feedback import (
    AdvisorFeedbackCreate, AdvisorFeedbackOut,
)
from app.services.feedback_llm_analyzer import feedback_llm_analyzer

router = APIRouter(tags=["Advisor Feedbacks"])


# ============================================================
# Helper : calculer le type d'override
# ============================================================
def compute_override_type(
    model_decision: str,
    advisor_decision: str,
) -> OverrideType:
    """
    Détermine automatiquement le type d'override.
    
    POSITIVE : le conseiller est PLUS PERMISSIF que le moteur
      - REJECTED → ACCEPTED   (le moteur rejetait, conseiller accepte)
      - REJECTED → PENDING    (le moteur rejetait, conseiller adoucit)
      - PENDING  → ACCEPTED   (en attente, conseiller valide)
    
    NEGATIVE : le conseiller est PLUS STRICT que le moteur
      - ACCEPTED → REJECTED   (le moteur acceptait, conseiller rejette)
      - ACCEPTED → PENDING    (le moteur acceptait, conseiller hésite)
      - PENDING  → REJECTED   (en attente, conseiller rejette)
    
    CONFIRM : accord total entre moteur et conseiller
    """
    if model_decision == advisor_decision:
        return OverrideType.CONFIRM

    # POSITIVE : le conseiller adoucit la décision du moteur
    if model_decision == "REJECTED" and advisor_decision in ("ACCEPTED", "PENDING"):
        return OverrideType.POSITIVE
    if model_decision == "PENDING" and advisor_decision == "ACCEPTED":
        return OverrideType.POSITIVE

    # NEGATIVE : le conseiller durcit la décision du moteur
    if model_decision == "ACCEPTED" and advisor_decision in ("REJECTED", "PENDING"):
        return OverrideType.NEGATIVE
    if model_decision == "PENDING" and advisor_decision == "REJECTED":
        return OverrideType.NEGATIVE

    # Cas non prévu (ne devrait pas arriver)
    return OverrideType.CONFIRM


# ============================================================
# POST /advisor-feedbacks
# ============================================================
@router.post(
    "/advisor-feedbacks",
    response_model=AdvisorFeedbackOut,
    summary="Creer un feedback conseiller (avec analyse LLM)",
    description="""
    Le conseiller donne son retour sur la decision du moteur IA.

    Le backend :
    1. Verifie que le dossier existe
    2. Calcule automatiquement l'override_type (POSITIVE/NEGATIVE/CONFIRM)
    3. Appelle Qwen 2.5 pour analyser la raison ecrite
    4. Marque le feedback comme fiable ou non
    5. Stocke en BDD avec le snapshot du dossier
    """,
)
def create_feedback(
    request: AdvisorFeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Verifier que le dossier existe
    file = db.query(ClientFile).filter(
        ClientFile.id == request.client_file_id
    ).first()

    if not file:
        raise HTTPException(
            404,
            f"Dossier ID {request.client_file_id} introuvable"
        )

    # 2. Valider les enums
    try:
        model_dec   = AdvisorDecision(request.model_decision)
        advisor_dec = AdvisorDecision(request.advisor_decision)
    except ValueError as e:
        raise HTTPException(400, f"Decision invalide : {str(e)}")

    # 3. Calculer le type d'override
    override_type = compute_override_type(
        request.model_decision,
        request.advisor_decision,
    )

    # 4. ANALYSE LLM du texte conseiller (Qwen 2.5)
    print(f"\n  [LLM] Analyse du feedback...")
    llm_analysis = feedback_llm_analyzer.analyze(
        advisor_reason     = request.advisor_reason,
        advisor_decision   = request.advisor_decision,
        model_decision     = request.model_decision,
        model_top_features = request.model_top_features,
    )
    print(f"  [LLM] is_reliable={llm_analysis['is_reliable']} "
          f"category={llm_analysis['reason_category']} "
          f"quality={llm_analysis['quality_score']}")

    # 5. Snapshot du dossier (toutes les features actuelles)
    context = dict(file.data)

    # 6. Creer le feedback
    feedback = AdvisorFeedback(
        client_file_id     = request.client_file_id,
        advisor_id         = current_user.id,
        model_score        = request.model_score,
        model_decision     = model_dec,
        model_top_features = request.model_top_features,
        triggered_rules    = [],
        advisor_decision   = advisor_dec,
        advisor_reason     = request.advisor_reason,
        override_type      = override_type,
        override_context   = context,
        model_version      = request.model_version,
        used_for_training  = False,
        llm_analysis       = llm_analysis,
        is_reliable        = llm_analysis["is_reliable"],
    )

    db.add(feedback)
    db.commit()
    db.refresh(feedback)

    return _to_out(feedback)


# ============================================================
# GET /advisor-feedbacks
# ============================================================
@router.get(
    "/advisor-feedbacks",
    response_model=List[AdvisorFeedbackOut],
    summary="Lister les feedbacks (admin)",
)
def list_feedbacks(
    override_type: Optional[str] = Query(default=None),
    only_reliable: bool = Query(
        default=False,
        description="Filtrer uniquement les feedbacks fiables",
    ),
    limit:  int = Query(default=100, le=500),
    offset: int = Query(default=0,   ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Liste les feedbacks avec filtres optionnels."""
    query = db.query(AdvisorFeedback)

    if override_type:
        try:
            query = query.filter(
                AdvisorFeedback.override_type == OverrideType(override_type)
            )
        except ValueError:
            raise HTTPException(400, f"override_type invalide")

    if only_reliable:
        query = query.filter(AdvisorFeedback.is_reliable == True)

    feedbacks = (
        query
        .order_by(AdvisorFeedback.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [_to_out(fb) for fb in feedbacks]


# ============================================================
# Helper de conversion vers Pydantic
# ============================================================
def _to_out(fb: AdvisorFeedback) -> AdvisorFeedbackOut:
    """Convertit un objet SQLAlchemy en Pydantic (gere les enums)."""
    return AdvisorFeedbackOut(
        id                = fb.id,
        client_file_id    = fb.client_file_id,
        advisor_id        = fb.advisor_id,
        model_score       = fb.model_score,
        model_decision    = fb.model_decision.value,
        advisor_decision  = fb.advisor_decision.value,
        advisor_reason    = fb.advisor_reason,
        override_type     = fb.override_type.value,
        llm_analysis      = fb.llm_analysis,
        is_reliable       = fb.is_reliable,
        model_version     = fb.model_version,
        used_for_training = fb.used_for_training,
        created_at        = fb.created_at,
    )