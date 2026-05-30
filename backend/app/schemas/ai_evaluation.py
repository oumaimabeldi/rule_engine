"""
Schemas pour le pipeline d'evaluation complet
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


# ─── Détails règles ────────────────────────────────────────
class RuleResult(BaseModel):
    rule_id:     int
    name:        str
    description: Optional[str] = None
    priority:    Optional[int] = None
    result:      Optional[bool] = None


class CalculationResult(BaseModel):
    rule_id:    int
    name:       str
    fields_set: List[str]


class ScoringAdjustment(BaseModel):
    rule_id:     int
    name:        str
    delta:       float
    description: Optional[str] = None


class AnomalyDetected(BaseModel):
    rule_id:     int
    name:        str
    description: Optional[str] = None


# ─── Validation / Eligibility ──────────────────────────────
class ValidationResult(BaseModel):
    passed:  bool
    details: List[RuleResult]


class CalculationDetails(BaseModel):
    details: List[CalculationResult]


# ─── SHAP ──────────────────────────────────────────────────
class FeatureContribution(BaseModel):
    feature:    str
    value:      float
    shap_value: float


class SHAPExplanations(BaseModel):
    top_positive: List[FeatureContribution]
    top_negative: List[FeatureContribution]


# ─── Request / Response ────────────────────────────────────
class EvaluateByIdRequest(BaseModel):
    client_file_id: int = Field(..., description="ID du dossier en BDD")


class EvaluateFullResponse(BaseModel):
    client_file_id:       Optional[int]
    client_label_in_db:   Optional[str]

    # Decision recommandee
    decision_recommended: Optional[str]
    score_final:          float
    blocking_reason:      Optional[str]
    pending_reason:       Optional[str] = None   # ← AJOUTÉ
    stopped_at_step:      Optional[str]

    # XGBoost
    ai_score:           float
    ai_category:        Optional[str]
    ai_decision:        Optional[str]
    model_prediction:   Optional[str] = None
    probabilities:      Optional[Dict[str, float]] = None
    shap_explanations:  Optional[SHAPExplanations] = None

    # Regles
    validation:           ValidationResult
    eligibility:          ValidationResult
    calculation:          CalculationDetails
    anomalies:            List[AnomalyDetected]
    scoring_adjustments:  List[ScoringAdjustment]


class ConfirmDecisionRequest(BaseModel):
    client_file_id:        int
    confirmed_decision:    str = Field(..., description="ACCEPTED|PENDING|REJECTED")
    advisor_comment:       Optional[str] = None


class ConfirmDecisionResponse(BaseModel):
    status:           str
    client_file_id:   int
    new_label:        str
    feedback_id:      Optional[int]
    message:          str