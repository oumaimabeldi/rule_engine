"""
Schemas Pydantic pour les feedbacks conseillers.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


# ============================================================
# REQUÊTE — Création d'un feedback
# ============================================================
class AdvisorFeedbackCreate(BaseModel):
    """Création d'un feedback depuis le frontend."""

    client_file_id: int = Field(
        ...,
        description="ID du dossier dans client_files",
    )

    # Décision du modèle IA (récupérée depuis le scoring précédent)
    model_score: float = Field(
        ..., ge=0, le=100,
        description="Score 0-100 donné par XGBoost",
    )
    model_decision: str = Field(
        ...,
        description="Décision modèle : ACCEPTED / PENDING / REJECTED",
    )
    model_top_features: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Top 5 features SHAP du modèle",
    )

    # Décision du conseiller
    advisor_decision: str = Field(
        ...,
        description="Décision conseiller : ACCEPTED / PENDING / REJECTED",
    )
    advisor_reason: str = Field(
        ..., min_length=20, max_length=2000,
        description="Justification détaillée (min 20 caractères)",
    )

    # Métadonnées
    model_version: Optional[str] = Field(
        default="xgboost-v1.0",
    )


# ============================================================
# RÉPONSE — Analyse LLM
# ============================================================
class LLMAnalysis(BaseModel):
    """Résultat de l'analyse LLM du texte conseiller."""

    is_reliable: bool = Field(
        ...,
        description="Le feedback est-il exploitable pour le training ?",
    )
    quality_score: float = Field(
        ..., ge=0, le=1,
        description="Score de qualité du feedback (0-1)",
    )
    reason_category: str = Field(
        ...,
        description="Catégorie : patrimoine / stabilite / anomalie / autre",
    )
    mentions_missing_features: List[str] = Field(
        default=[],
        description="Features mentionnées mais absentes du modèle",
    )
    summary: str = Field(
        ...,
        description="Résumé court de la raison (max 200 caractères)",
    )


# ============================================================
# RÉPONSE — Feedback créé
# ============================================================
class AdvisorFeedbackOut(BaseModel):
    """Feedback tel que retourné par l'API."""

    id:                int
    client_file_id:    int
    advisor_id:        int
    model_score:       float
    model_decision:    str
    advisor_decision:  str
    advisor_reason:    str
    override_type:     str
    llm_analysis:      Optional[Dict[str, Any]] = None
    is_reliable:       bool = True
    model_version:     Optional[str] = None
    used_for_training: bool
    created_at:        datetime

    class Config:
        from_attributes = True