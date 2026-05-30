"""
Service singleton de scoring IA (XGBoost + SHAP).
Charge le modele UNE SEULE FOIS au demarrage de FastAPI.
"""
import json
import pickle
from threading import Lock
from typing import Dict, Any, Optional

import numpy as np
import pandas as pd
import shap

from app.ai.prepare_features import (
    encode_categorical,
    encode_booleans,
    handle_missing_values,
    create_derived_features,
    drop_unused_columns,
    LABEL_REVERSE,
)

MODEL_DIR     = "/app/app/ai/models"
MODEL_PATH    = f"{MODEL_DIR}/xgboost_scorer.pkl"
FEATURES_PATH = f"{MODEL_DIR}/feature_names.json"

SCORE_CATEGORIES = [
    (80, "A", "SAFE"),
    (60, "B", "SAFE"),
    (40, "C", "REVIEW"),
    (0,  "D", "NOT_SAFE"),
]


class AIScoringService:
    """
    Singleton : modele charge une seule fois au demarrage.
    Partage entre tous les appels API.
    """
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._load()
        self._initialized = True

    def _load(self):
        print("\n" + "=" * 60)
        print("  Initialisation moteur IA...")
        with open(MODEL_PATH, "rb") as f:
            self.model = pickle.load(f)
        with open(FEATURES_PATH) as f:
            self.feature_names = json.load(f)
        self.explainer = shap.TreeExplainer(self.model)
        print(f"  XGBoost charge : {len(self.feature_names)} features")
        print(f"  SHAP TreeExplainer pret")
        print("=" * 60 + "\n")

    def _prepare(self, client_data: Dict[str, Any]) -> pd.DataFrame:
        """Pipeline CRISP-DM identique au training."""
        df = pd.DataFrame([client_data])
        df = encode_categorical(df)
        df = encode_booleans(df)
        df = handle_missing_values(df)
        df = create_derived_features(df)
        df = drop_unused_columns(df)

        # Ajouter features manquantes a 0 (robustesse)
        for feat in self.feature_names:
            if feat not in df.columns:
                df[feat] = 0.0

        return df[self.feature_names].astype(float)

    @staticmethod
    def _weighted_score(proba: np.ndarray) -> float:
        """score = (P_ACC x 1.0 + P_PEND x 0.5 + P_REJ x 0.0) x 100"""
        return round(float(proba[2] * 1.0 + proba[1] * 0.5) * 100, 2)

    @staticmethod
    def _get_category(score: float):
        """Map score → (categorie, decision)."""
        for threshold, cat, decision in SCORE_CATEGORIES:
            if score >= threshold:
                return cat, decision
        return "D", "NOT_SAFE"

    def _explain(self, X: pd.DataFrame, pred_cls: int, top_n: int = 5) -> Dict:
        """Top features positives/negatives via SHAP."""
        shap_values = self.explainer.shap_values(X)

        if isinstance(shap_values, list):
            shap_cls = shap_values[pred_cls][0]
        elif len(shap_values.shape) == 3:
            shap_cls = shap_values[0, :, pred_cls]
        else:
            shap_cls = shap_values[0]

        contribs = [
            {
                "feature":    feat,
                "value":      float(X.iloc[0, i]),
                "shap_value": float(shap_cls[i]),
            }
            for i, feat in enumerate(self.feature_names)
        ]

        return {
            "top_positive": sorted(
                [c for c in contribs if c["shap_value"] > 0],
                key=lambda x: x["shap_value"], reverse=True
            )[:top_n],
            "top_negative": sorted(
                [c for c in contribs if c["shap_value"] < 0],
                key=lambda x: x["shap_value"]
            )[:top_n],
        }

    def score_file(
        self,
        client_data:    Dict[str, Any],
        client_file_id: Optional[int] = None,
        label_in_db:    Optional[str] = None,
    ) -> Dict:
        """Score complet d'un dossier."""
        X        = self._prepare(client_data)
        proba    = self.model.predict_proba(X)[0]
        pred_cls = int(np.argmax(proba))
        pred_lbl = LABEL_REVERSE[pred_cls]

        score              = self._weighted_score(proba)
        category, decision = self._get_category(score)
        explanations       = self._explain(X, pred_cls, top_n=5)

        return {
            "client_file_id":      client_file_id,
            "model_prediction":    pred_lbl,
            "decision":            decision,
            "score":               score,
            "category":            category,
            "probabilities": {
                "REJECTED": round(float(proba[0]), 4),
                "PENDING":  round(float(proba[1]), 4),
                "ACCEPTED": round(float(proba[2]), 4),
            },
            "explanations":        explanations,
            "client_segment":      client_data.get("segment"),
            "client_label_in_db":  label_in_db,
            "model_version":       "v1.0",
        }


# Instance globale chargee au demarrage
ai_scoring_service = AIScoringService()