"""
Table des retours conseillers sur les décisions du moteur IA.

C'est la SOURCE du Rule Learning :
  Retours conseillers → Decision Tree → rule_suggestions / rule_modifications

Override types :
  POSITIVE : moteur dit REJECTED, conseiller dit ACCEPTED
  NEGATIVE : moteur dit ACCEPTED, conseiller dit REJECTED  
  CONFIRM  : moteur et conseiller d'accord
"""
from typing import Optional
from datetime import datetime
from sqlalchemy import String, JSON, Integer, Float, ForeignKey, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class OverrideType(str, enum.Enum):
    POSITIVE = "POSITIVE"   # moteur REJECTED → conseiller ACCEPTED
    NEGATIVE = "NEGATIVE"   # moteur ACCEPTED → conseiller REJECTED
    CONFIRM  = "CONFIRM"    # accord moteur/conseiller (pour enrichir le ML)


class AdvisorDecision(str, enum.Enum):
    ACCEPTED = "ACCEPTED"
    PENDING  = "PENDING"
    REJECTED = "REJECTED"


class AdvisorFeedback(BaseModel):
    """
    Retour d'un conseiller sur la décision du moteur IA pour un dossier.
    
    Workflow :
    1. Moteur IA analyse le dossier → score + décision
    2. Conseiller reçoit le résultat
    3. Conseiller valide ou override la décision + explique pourquoi
    4. Feedback stocké ici
    5. Tous les N feedbacks → Rule Learning se déclenche
       → génère des rule_suggestions / rule_modifications
    """
    __tablename__ = "advisor_feedbacks"

    # ── Dossier concerné ─────────────────────────────────────
    client_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("client_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Décision du moteur IA ────────────────────────────────
    model_score: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    model_decision: Mapped[AdvisorDecision] = mapped_column(
        PG_ENUM(AdvisorDecision, name="advisor_decision_enum", create_type=False),
        nullable=False,
        index=True,
    )
    # Top 5 features SHAP qui ont motivé la décision du modèle
    # ex: {"taeap": 0.35, "rav_per_person": -0.28, "banking_records": 0.18}
    model_top_features: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )
    # Règles JSON Logic déclenchées
    triggered_rules: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )

    # ── Décision du conseiller ───────────────────────────────
    advisor_decision: Mapped[AdvisorDecision] = mapped_column(
        PG_ENUM(AdvisorDecision, name="advisor_decision_enum", create_type=False),
        nullable=False,
        index=True,
    )
    # Raison écrite par le conseiller (texte libre)
    # C'est ce texte que le LLM va analyser pour extraire des règles
    advisor_reason: Mapped[str] = mapped_column(
        String(2000), nullable=False
    )

    # ── Type d'override ──────────────────────────────────────
    override_type: Mapped[OverrideType] = mapped_column(
        PG_ENUM(OverrideType, name="override_type_enum", create_type=False),
        nullable=False,
        index=True,
    )

    # ── Contexte de l'override ───────────────────────────────
    # Champs spécifiques qui ont motivé la décision du conseiller
    # ex: {"age_end_of_loan": 77, "is_civil_servant": true,
    #      "property_value": 450000, "rule_overridden": "VAL-ID-04"}
    override_context: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )

    # ── Conseiller ───────────────────────────────────────────
    advisor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )

    # ── MLOps : traçabilité du modèle ────────────────────────
    # Version du modèle XGBoost qui a produit le score
    model_version: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    # Ce feedback a-t-il déjà été utilisé pour un retrain ?
    used_for_training: Mapped[bool] = mapped_column(
        default=False, nullable=False
    )
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    
    # ── Analyse LLM du texte conseiller ──────────────────────
    # Résultat de l'analyse Qwen 2.5 du champ advisor_reason
    # {
    #   "is_reliable": bool,
    #   "quality_score": float (0-1),
    #   "reason_category": "patrimoine" | "stabilite" | "anomalie" | ...,
    #   "mentions_missing_features": ["property_value", "garant_familial"],
    #   "summary": "résumé court de la raison"
    # }
    llm_analysis: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )

    # Indique si le feedback est fiable pour le training
    # Calculé depuis llm_analysis.is_reliable
    is_reliable: Mapped[bool] = mapped_column(
        default=True, nullable=False
    )


    # ── Index composites pour le Rule Learning ───────────────
    __table_args__ = (
        # "Tous les feedbacks POSITIVE non encore utilisés" → requête Rule Learning
        Index("ix_advisor_feedbacks_override_trained",
              "override_type", "used_for_training"),
        # "Feedbacks d'un conseiller" → UI dashboard
        Index("ix_advisor_feedbacks_advisor_decision",
              "advisor_id", "advisor_decision"),
    )