"""
Schemas Pydantic pour les versions du modele ML.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


# ============================================================
# REQUETE — Lancer un retrain
# ============================================================
class RetrainRequest(BaseModel):
    description: Optional[str] = Field(
        default="Retrain manuel via interface",
        max_length=500,
    )


# ============================================================
# REPONSE — Resultat du retrain
# ============================================================
class RetrainResponse(BaseModel):
    status: str
    version: str
    model_status: str
    is_active: bool
    auto_approved: bool
    metrics: Dict[str, Any]
    previous_accuracy: float
    version_id: int


# ============================================================
# REPONSE — Version dans la liste
# ============================================================
class ModelVersionOut(BaseModel):
    id: int
    version: str
    model_type: str
    description: Optional[str] = None
    training_dataset_size: Optional[int] = None
    metrics: Dict[str, Any]
    hyperparameters: Optional[Dict[str, Any]] = None
    file_path: Optional[str] = None
    is_active: bool
    status: str
    trained_at: datetime
    trained_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    approved_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# REQUETE — Approuver une version
# ============================================================
class ApproveVersionRequest(BaseModel):
    comment: Optional[str] = Field(default=None, max_length=500)
# ============================================================
# MLOps ORCHESTRATOR
# ============================================================
class MLOpsRunRequest(BaseModel):
    description: Optional[str] = Field(
        default="MLOps run complet",
        max_length=500,
    )
    run_xgboost: bool = Field(default=True)
    run_rule_learning: bool = Field(default=True)
    rule_learning_min_confidence: float = Field(default=0.70, ge=0, le=1)
    rule_learning_min_support: int = Field(default=3, ge=1)


class MLOpsRunResponse(BaseModel):
    started_at:       str
    finished_at:      Optional[str] = None
    duration_seconds: Optional[float] = None
    overall_status:   str
    xgboost:          Optional[Dict[str, Any]] = None
    rule_learning:    Optional[Dict[str, Any]] = None
    errors:           List[str] = []


class MLOpsStatusResponse(BaseModel):
    active_model:     Optional[Dict[str, Any]] = None
    model_versions:   Dict[str, int]
    rule_suggestions: Dict[str, int]
    feedbacks:        Dict[str, int]
    needs_attention:  bool