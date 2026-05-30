"""
Schemas Pydantic pour le Rule Learning Engine.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# ============================================================
# REQUÊTES
# ============================================================
class RunPipelineRequest(BaseModel):
    """Paramètres pour déclencher le pipeline."""
    override_type:  str   = Field(
        default="POSITIVE",
        description="POSITIVE / NEGATIVE / CONFIRM",
    )
    min_confidence: float = Field(
        default=0.70, ge=0.5, le=1.0,
        description="Confiance minimale des patterns",
    )
    min_support:    int   = Field(
        default=3, ge=1,
        description="Nombre minimum de cas par pattern",
    )


class ReviewRequest(BaseModel):
    """Approbation ou rejet d'une suggestion."""
    comment: Optional[str] = Field(
        default=None, max_length=2000,
        description="Commentaire du conseiller",
    )


# ============================================================
# RÉPONSES
# ============================================================
class PipelineRunResponse(BaseModel):
    """Résultat d'un run du pipeline."""
    status:           str
    message:          str
    n_feedbacks:      int = 0
    n_patterns:       int = 0
    n_suggestions:    int = 0
    suggestion_ids:   List[int] = []


class RuleSuggestionOut(BaseModel):
    """Suggestion telle qu'envoyée au frontend."""
    id:                  int
    name:                str
    category:            str
    description:         Optional[str] = None
    suggested_logic:     Dict[str, Any]
    support:             int
    confidence:          float
    coverage:            Optional[float] = None
    llm_explanation:     Optional[str] = None
    backtest_result:     Optional[Dict[str, Any]] = None
    source_model_version: Optional[str] = None
    status:              str
    review_comment:      Optional[str] = None
    created_at:          datetime
    linked_rule_id:      Optional[int] = None

    class Config:
        from_attributes = True


class PipelineStatsResponse(BaseModel):
    """Statistiques globales."""
    feedbacks:     Dict[str, int]
    suggestions:   Dict[str, int]
    model_version: str