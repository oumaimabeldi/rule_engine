"""
Schemas Pydantic pour les endpoints IA.
"""
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


# ============================================================
# REQUÊTES
# ============================================================
class ScoreRequest(BaseModel):
    """Scoring depuis un JSON CRM externe."""
    client_data: Dict[str, Any] = Field(
        ...,
        description="Donnees completes du dossier client (JSON CRM)",
    )


class ScoreByIdRequest(BaseModel):
    """Scoring depuis un dossier existant en BDD."""
    client_file_id: int = Field(
        ...,
        description="ID du dossier dans la table client_files",
        examples=[1],
    )


# ============================================================
# RÉPONSE
# ============================================================
class FeatureContribution(BaseModel):
    """Contribution d'une feature au score (SHAP)."""
    feature:    str   = Field(..., description="Nom de la feature")
    value:      float = Field(..., description="Valeur pour ce dossier")
    shap_value: float = Field(..., description="Impact +positif / -negatif")


class Explanations(BaseModel):
    """Explications SHAP."""
    top_positive: List[FeatureContribution] = Field(
        ..., description="Features qui ont pousse VERS la decision"
    )
    top_negative: List[FeatureContribution] = Field(
        ..., description="Features qui ont pousse CONTRE la decision"
    )


class Probabilities(BaseModel):
    """Probabilites XGBoost par classe."""
    REJECTED: float
    PENDING:  float
    ACCEPTED: float


class ScoreResponse(BaseModel):
    """Reponse complete du moteur de scoring IA."""

    client_file_id:     Optional[int] = Field(
        default=None,
        description="ID BDD si score-by-id",
    )
    model_prediction:   str = Field(
        ..., description="ACCEPTED / PENDING / REJECTED",
    )
    decision:           str = Field(
        ..., description="SAFE / REVIEW / NOT_SAFE",
    )
    score:              float = Field(
        ..., ge=0, le=100, description="Score pondere 0 a 100",
    )
    category:           str = Field(
        ..., description="A>=80 / B>=60 / C>=40 / D<40",
    )
    probabilities:      Probabilities
    explanations:       Explanations
    client_segment:     Optional[str] = None
    client_label_in_db: Optional[str] = Field(
        default=None,
        description="Label stocke en BDD (comparaison modele vs regles)",
    )
    model_version:      str = Field(default="v1.0")