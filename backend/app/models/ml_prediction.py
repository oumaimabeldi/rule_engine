from typing import Optional
from sqlalchemy import String, JSON, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class ModelType(str, enum.Enum):
    """Type de modèle ML qui a produit la prédiction."""
    SCORING = "SCORING"
    ANOMALY = "ANOMALY"
    RULE_LEARNING = "RULE_LEARNING"
    BANK_MATCHING = "BANK_MATCHING"


class ScoringCategory(str, enum.Enum):
    """Catégorie de scoring d'un dossier."""
    A = "A"  # Premium : score >= 80
    B = "B"  # Standard : 60-79
    C = "C"  # À surveiller : 40-59
    D = "D"  # Risque : < 40


class MLPrediction(BaseModel):
    """
    Prédiction d'un modèle ML pour un dossier client.
    
    Stocke à la fois le résultat (score, catégorie) et l'explication
    (SHAP values) pour assurer la traçabilité et l'explicabilité.
    
    Cette table est centrale pour :
    - L'audit des décisions automatiques
    - L'analyse de dérive du modèle
    - La justification au conseiller (via SHAP)
    """
    __tablename__ = "ml_predictions"

    # Lien vers le dossier prédit
    client_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("client_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Type de modèle (SCORING, ANOMALY, RULE_LEARNING, BANK_MATCHING)
    model_type: Mapped[ModelType] = mapped_column(
        PG_ENUM(ModelType, name="ml_model_type", create_type=False),
        nullable=False,
        index=True,
    )

    # Version du modèle (ex: "scoring-v1.2")
    model_version: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Score numérique 0-100 (pour SCORING)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Catégorie A/B/C/D (pour SCORING)
    category: Mapped[Optional[ScoringCategory]] = mapped_column(
        PG_ENUM(ScoringCategory, name="scoring_category", create_type=False),
        nullable=True,
    )

    # Label prédit (ACCEPTED/PENDING/REJECTED)
    predicted_label: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Confiance de la prédiction 0-1
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Contributions SHAP par feature (explicabilité)
    shap_values: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Métadonnées (timing, features utilisées, hyperparams)
    prediction_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Index composite pour requête typique : "dernière prédiction de ce dossier pour ce type"
    __table_args__ = (
        Index(
            "ix_ml_predictions_file_type",
            "client_file_id", "model_type",
        ),
    )