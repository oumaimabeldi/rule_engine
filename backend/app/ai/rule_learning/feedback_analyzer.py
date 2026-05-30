"""
Feedback Analyzer
=================
Charge et prépare les retours conseillers (advisor_feedbacks)
pour le Rule Learning Engine.
"""
import pandas as pd
import numpy as np
from typing import Optional, Tuple
from sqlalchemy.orm import Session

from app.models.advisor_feedback import AdvisorFeedback, OverrideType
from app.ai.prepare_features import (
    encode_categorical, encode_booleans,
    handle_missing_values, create_derived_features,
    drop_unused_columns,
)


class FeedbackAnalyzer:
    """Charge et prépare les feedbacks conseillers."""

    def __init__(self, db: Session):
        self.db = db

    def load_feedbacks(
        self,
        override_type: Optional[OverrideType] = None,
        min_feedbacks: int = 10,
    ) -> pd.DataFrame:
        """
        Charge les feedbacks depuis la BDD.
        Si override_type=None, charge TOUS les feedbacks.
        """
        query = self.db.query(AdvisorFeedback)

        if override_type:
            query = query.filter(
                AdvisorFeedback.override_type == override_type
            )

        feedbacks = query.all()

        if len(feedbacks) < min_feedbacks:
            print(f"  Pas assez de feedbacks ({len(feedbacks)} < {min_feedbacks})")
            return pd.DataFrame()

        print(f"  {len(feedbacks)} feedbacks chargés")

        records = []
        for fb in feedbacks:
            if not fb.override_context:
                continue
            d = dict(fb.override_context)
            d["override_type"]    = fb.override_type.value
            d["advisor_reason"]   = fb.advisor_reason
            d["model_score"]      = fb.model_score
            d["model_decision"]   = fb.model_decision.value
            d["advisor_decision"] = fb.advisor_decision.value
            d["feedback_id"]      = fb.id
            records.append(d)

        if not records:
            return pd.DataFrame()

        df = pd.DataFrame(records)
        print(f"  DataFrame feedbacks : {df.shape}")
        return df

    def prepare_features_for_learning(
        self,
        df: pd.DataFrame,
        target_override_type: OverrideType = OverrideType.POSITIVE,
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Applique le pipeline CRISP-DM.
        Le label y = 1 si override_type matche la cible, 0 sinon.
        """
        meta_cols = [
            "override_type", "advisor_reason", "model_score",
            "model_decision", "advisor_decision", "feedback_id",
        ]
        y_raw = df["override_type"].copy()
        X_raw = df.drop(columns=meta_cols, errors="ignore")

        X_raw = encode_categorical(X_raw)
        X_raw = encode_booleans(X_raw)
        X_raw = handle_missing_values(X_raw)
        X_raw = create_derived_features(X_raw)
        X_raw = drop_unused_columns(X_raw)

        # Label binaire : 1 si match la cible, 0 sinon
        y = (y_raw == target_override_type.value).astype(int)

        return X_raw, y

    def get_stats(self) -> dict:
        """Statistiques sur les feedbacks disponibles."""
        total    = self.db.query(AdvisorFeedback).count()
        positive = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.override_type == OverrideType.POSITIVE
        ).count()
        negative = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.override_type == OverrideType.NEGATIVE
        ).count()
        confirm  = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.override_type == OverrideType.CONFIRM
        ).count()
        unused   = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.used_for_training == False
        ).count()

        return {
            "total":    total,
            "positive": positive,
            "negative": negative,
            "confirm":  confirm,
            "unused":   unused,
        }