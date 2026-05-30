from typing import Optional
from datetime import datetime
from sqlalchemy import String, JSON, Integer, Boolean, ForeignKey, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.sql import func

from app.models.base import BaseModel
from app.models.ml_prediction import ModelType  # Réutilise l'ENUM existant
import enum


class ModelVersionStatus(str, enum.Enum):
    """Statut d'une version de modèle dans le pipeline MLOps."""
    PENDING  = "PENDING"    # En attente de validation admin
    APPROVED = "APPROVED"   # Approuvé (peut être is_active)
    ARCHIVED = "ARCHIVED"   # Ancien modèle, plus utilisé
    REJECTED = "REJECTED"   # Refusé par admin (performance insuffisante)

class MLModelVersion(BaseModel):
    """
    Version d'un modèle ML entraîné.
    
    Permet :
    - L'audit (quel modèle a fait quelle prédiction quand)
    - Le rollback (revenir à une version antérieure si dérive)
    - La comparaison de versions (v1 vs v2 sur les mêmes données)
    
    Un seul modèle par type peut être actif (is_active=True) à la fois.
    """
    __tablename__ = "ml_model_versions"

    # Type de modèle (réutilise l'ENUM ml_model_type créé dans la migration 2)
    model_type: Mapped[ModelType] = mapped_column(
        PG_ENUM(ModelType, name="ml_model_type", create_type=False),
        nullable=False,
        index=True,
    )

    # Version sémantique
    version: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Description (changelog)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Données d'entraînement
    training_dataset_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Métriques d'évaluation (accuracy, precision, recall, F1, AUC, etc.)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Hyperparamètres utilisés
    hyperparameters: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Liste des features utilisées
    feature_names: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Chemin vers le fichier .pkl du modèle
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # ID du run MLflow associé (pour cross-référence)
    mlflow_run_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Modèle actif (un seul par type)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )

    # Date d'entraînement
    trained_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True), server_default=func.now(), nullable=False
        )
    # Statut du modele dans le pipeline MLOps
    status: Mapped[ModelVersionStatus] = mapped_column(
        PG_ENUM(
            ModelVersionStatus,
            name="model_version_status_enum",
            create_type=True,
        ),
        nullable=False,
        default=ModelVersionStatus.PENDING,
        index=True,
    )

    # Si admin valide manuellement, on stocke quand
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approved_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Admin qui a déclenché l'entraînement (NULL si automatique via cron)
    trained_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Index composite : "modèle actif par type" (requête très fréquente)
    __table_args__ = (
        Index("ix_ml_model_versions_type_active", "model_type", "is_active"),
    )