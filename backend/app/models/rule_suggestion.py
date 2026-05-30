from typing import Optional
from datetime import datetime
from sqlalchemy import String, JSON, Integer, Float, ForeignKey, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class RuleSuggestionCategory(str, enum.Enum):
    """Catégorie de la règle suggérée (réutilise les catégories du moteur)."""
    VALIDATION = "VALIDATION"
    ELIGIBILITY = "ELIGIBILITY"
    CALCULATION = "CALCULATION"
    ANOMALY = "ANOMALY"
    SCORING = "SCORING"


class SuggestionStatus(str, enum.Enum):
    """Statut du workflow de validation admin."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MODIFIED = "MODIFIED"  # admin a modifié avant d'approuver


class RuleSuggestion(BaseModel):
    """
    Règle proposée par le système IA, en attente de validation admin.
    
    Workflow :
    1. Decision Tree extrait des règles candidates depuis l'historique
    2. LLM raffine et explique en langage naturel
    3. Backtest sur dossiers historiques pour mesurer l'impact
    4. INSERT ici avec status=PENDING
    5. Admin approuve/rejette via UI Angular
    6. Si APPROVED → INSERT dans table rules (rule_logic = suggested_logic)
    """
    __tablename__ = "rule_suggestions"

    # Identification
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[RuleSuggestionCategory] = mapped_column(
        PG_ENUM(RuleSuggestionCategory, name="rule_suggestion_category", create_type=False),
        nullable=False,
        index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Logique JSON Logic proposée
    suggested_logic: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Métriques statistiques d'extraction
    support: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    coverage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Explication générée par le LLM
    llm_explanation: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    # Résultat du backtest (impact sur dossiers historiques)
    backtest_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Traçabilité du modèle qui a généré cette suggestion
    source_model_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Workflow de validation
    status: Mapped[SuggestionStatus] = mapped_column(
        PG_ENUM(SuggestionStatus, name="suggestion_status", create_type=False),
        nullable=False,
        default=SuggestionStatus.PENDING,
        index=True,
    )

    # Audit de la décision admin
    reviewed_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_comment: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Si approuvée, lien vers la règle créée dans la table rules
    linked_rule_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("rules.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Index composite : "suggestions PENDING par catégorie" (le plus fréquent en UI admin)
    __table_args__ = (
        Index("ix_rule_suggestions_status_category", "status", "category"),
    )