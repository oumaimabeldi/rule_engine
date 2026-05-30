from typing import Optional
from datetime import datetime
from sqlalchemy import String, JSON, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class ModificationType(str, enum.Enum):
    """Type de modification proposée."""
    THRESHOLD = "THRESHOLD"  # changer un seuil (ex: TAEAP 35% → 33%)
    LOGIC = "LOGIC"          # modifier la logique JSON Logic
    PRIORITY = "PRIORITY"    # changer la priorité d'exécution
    STATUS = "STATUS"        # activer/désactiver la règle


class ModificationStatus(str, enum.Enum):
    """Statut du workflow de validation admin."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class RuleModification(BaseModel):
    """
    Modification proposée sur une règle existante.
    
    Cas typique : le module Threshold Optimization (Optuna) détermine
    qu'un seuil pourrait être amélioré. Au lieu de l'appliquer
    directement, on crée une suggestion ici qui passe par la
    validation admin (workflow human-in-the-loop).
    """
    __tablename__ = "rule_modifications"

    # La règle visée
    rule_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Type de modification
    modification_type: Mapped[ModificationType] = mapped_column(
        PG_ENUM(ModificationType, name="modification_type", create_type=False),
        nullable=False,
        index=True,
    )

    # Avant / Après
    current_value: Mapped[dict] = mapped_column(JSON, nullable=False)
    proposed_value: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Justification (texte généré par LLM ou explication statistique)
    reason: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    # Impact attendu (ex: "Va rejeter 12% de dossiers en plus")
    expected_impact: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Résultat du backtest
    backtest_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Workflow de validation
    status: Mapped[ModificationStatus] = mapped_column(
        PG_ENUM(ModificationStatus, name="modification_status", create_type=False),
        nullable=False,
        default=ModificationStatus.PENDING,
        index=True,
    )

    # Audit
    reviewed_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_comment: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)