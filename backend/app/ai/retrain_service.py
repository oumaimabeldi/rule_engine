"""
Retrain Service avec MLflow Tracking
=====================================
Reentraine le modele XGBoost avec :
  - TOUS les dossiers client_files labellises (SYNTHETIC + REAL)
  - Les feedbacks conseillers fiables (is_reliable=true)

Strategie Continuous Learning :
  - Synthetiques : base initiale (8000 dossiers PFE)
  - Reels        : decisions reelles des conseillers
  - Feedbacks    : corrections explicites (overrides)

Pipeline complet avec tracking MLflow :
  1. Charge donnees + feedbacks
  2. Applique CRISP-DM
  3. Entraine nouveau XGBoost + log dans MLflow
  4. Compare avec modele actif
  5. Decide : APPROVED auto (si >= seuil) ou PENDING
  6. Sauvegarde .pkl + insere en BDD + log artifact MLflow
"""
import json
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, List

from sqlalchemy.orm import Session
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix,
)
from xgboost import XGBClassifier

from app.models.client_file import ClientFile, ClientFileSource, ClientFileLabel
from app.models.advisor_feedback import AdvisorFeedback
from app.models.ml_model_version import MLModelVersion, ModelVersionStatus
from app.models.ml_prediction import ModelType
from app.ai.prepare_features import (
    encode_categorical, encode_booleans,
    handle_missing_values, create_derived_features,
    drop_unused_columns,
)
from app.services.mlflow_tracker import MLflowTracker


MODELS_DIR = Path("/app/app/ai/models")

# ─── STRATEGIE : CONTINUOUS LEARNING ──────────────────────
MIN_ACCEPTABLE_ACCURACY = 0.90


# ============================================================
# HYPERPARAMETRES DE BASE
# ============================================================
HYPERPARAMS = {
    "n_estimators":   300,
    "max_depth":      6,
    "learning_rate":  0.05,
    "objective":      "multi:softprob",
    "num_class":      3,
    "random_state":   42,
    "eval_metric":    "mlogloss",
}

LABEL_MAP = {
    "ACCEPTED": 0,
    "PENDING":  1,
    "REJECTED": 2,
}
LABEL_MAP_INV = {v: k for k, v in LABEL_MAP.items()}


class RetrainService:
    """Service d'entrainement automatique du modele XGBoost."""

    def __init__(self, db: Session):
        self.db = db
        self.mlflow = MLflowTracker(experiment_name="xgboost-scoring")

    # ========================================================
    # MÉTHODE PRINCIPALE
    # ========================================================
    def run_retrain(
        self,
        triggered_by_user_id: Optional[int] = None,
        description: str = "Retrain automatique",
    ) -> Dict:
        """Lance le pipeline complet de retrain avec tracking MLflow."""
        print("\n" + "=" * 60)
        print("  RETRAIN PIPELINE (avec MLflow)")
        print("=" * 60)

        new_version = self._generate_next_version()

        with self.mlflow.start_run(
            run_name = f"retrain_v{new_version}",
            tags     = {
                "model_type":   "xgboost",
                "version":      new_version,
                "triggered_by": str(triggered_by_user_id) if triggered_by_user_id else "auto",
                "description":  description[:200],
            },
        ) as mlflow_run_id:

            # ── [1] Charger donnees ──────────────────────
            print("\n  [1/6] Chargement des donnees...")
            df = self._load_training_data()
            print(f"      Total samples : {len(df)}")
            self.mlflow.log_metrics({"dataset_size": len(df)})

            # ── [2] Preparer features ─────────────────────
            print("\n  [2/6] Preparation des features (CRISP-DM)...")
            X, y = self._prepare_features(df)
            print(f"      X : {X.shape}  y : {y.shape}")
            print(f"      Distribution :")
            for label, count in y.value_counts().items():
                print(f"        {LABEL_MAP_INV[label]}: {count}")
                self.mlflow.log_metrics({
                    f"samples_{LABEL_MAP_INV[label]}": int(count)
                })

            self.mlflow.log_metrics({"n_features": X.shape[1]})

            # ── [3] Entrainer + log hyperparams ──────────
            print("\n  [3/6] Entrainement XGBoost...")
            self.mlflow.log_params(HYPERPARAMS)
            self.mlflow.log_params({
                "training_strategy":       "continuous_learning",
                "min_acceptable_accuracy": MIN_ACCEPTABLE_ACCURACY,
            })

            model, metrics = self._train_model(X, y)
            print(f"      Accuracy : {metrics['accuracy']:.4f}")
            print(f"      F1 macro : {metrics['f1_macro']:.4f}")

            self.mlflow.log_metrics(metrics)

            # ── [4] Comparer avec modele actif ────────────
            print("\n  [4/6] Comparaison avec modele actif...")
            current = self._get_active_model()
            if current:
                current_acc = current.metrics.get("accuracy", 0)
                new_acc     = metrics["accuracy"]
                print(f"      Ancien : v{current.version} = {current_acc:.4f}")
                print(f"      Nouveau              = {new_acc:.4f}")
                print(f"      Difference : {(new_acc - current_acc) * 100:+.2f}%")
                self.mlflow.log_metrics({
                    "previous_accuracy": current_acc,
                    "accuracy_delta":    new_acc - current_acc,
                })
            else:
                current_acc = 0
                print(f"      Aucun modele actif precedent")

            # ── [5] Decider du statut ─────────────────────
            print("\n  [5/6] Decision automatique...")
            auto_approve = self._should_auto_approve(metrics, current)

            if auto_approve:
                status    = ModelVersionStatus.APPROVED
                is_active = True
                print(f"      AUTO APPROVED")
            else:
                status    = ModelVersionStatus.PENDING
                is_active = False
                print(f"      PENDING (attente admin)")

            self.mlflow.log_params({
                "auto_approved": auto_approve,
                "model_status":  status.value,
            })

            # ── [6] Sauvegarder + log artifact MLflow ────
            print("\n  [6/6] Sauvegarde...")
            file_path = self._save_model_file(model, new_version)

            self.mlflow.log_artifact(file_path, artifact_path="model")
            self.mlflow.log_dict(metrics, "metrics.json")
            self.mlflow.log_dict(
                {"features": X.columns.tolist()},
                "feature_names.json",
            )

            version = self._save_to_db(
                new_version, metrics, file_path, X.columns.tolist(),
                len(df), status, is_active,
                triggered_by_user_id, description,
                mlflow_run_id=mlflow_run_id,
            )

            if auto_approve and current:
                current.is_active = False
                current.status    = ModelVersionStatus.ARCHIVED
                self.db.commit()
                print(f"      v{current.version} archive (is_active=false)")

            self.db.commit()

            print("\n" + "=" * 60)
            print(f"  OK Nouvelle version : v{new_version}")
            print(f"     Status        : {status.value}")
            print(f"     Active        : {is_active}")
            print(f"     Accuracy      : {metrics['accuracy']:.4f}")
            if mlflow_run_id:
                print(f"     MLflow run    : {self.mlflow.get_run_url(mlflow_run_id)}")
            print("=" * 60)

            return {
                "status":         "success",
                "version":        new_version,
                "model_status":   status.value,
                "is_active":      is_active,
                "auto_approved":  auto_approve,
                "metrics":        metrics,
                "previous_accuracy": current_acc,
                "version_id":     version.id,
                "mlflow_run_id":  mlflow_run_id,
            }

    # ========================================================
    # ÉTAPE 1 — Charger données + feedbacks fiables
    # ========================================================
    def _load_training_data(self) -> pd.DataFrame:
        """
        Charge TOUS les dossiers labellises (synthetiques + reels)
        + feedbacks conseillers fiables.

        Strategie Continuous Learning :
        - Synthetiques = base initiale (8000 dossiers PFE)
        - Reels        = decisions reelles des conseillers
        - Feedbacks    = corrections explicites (overrides)

        Plus on accumule de reels, plus le modele se calibre
        sur la realite du marche.
        """
        # ── 1. Tous les dossiers labellises (SYNTHETIC + REAL) ──
        rows = self.db.query(ClientFile).filter(
            ClientFile.label.isnot(None),
        ).all()

        # Comptage pour traceabilite
        n_synthetic = sum(
            1 for r in rows
            if r.source == ClientFileSource.SYNTHETIC
        )
        n_real = sum(
            1 for r in rows
            if r.source == ClientFileSource.REAL
        )
        print(f"      Dossiers SYNTHETIC : {n_synthetic}")
        print(f"      Dossiers REAL      : {n_real}")

        # Log dans MLflow pour traceabilite
        self.mlflow.log_metrics({
            "n_synthetic_samples": n_synthetic,
            "n_real_samples":      n_real,
        })

        records = []
        for r in rows:
            d = dict(r.data)
            label = r.label.value if hasattr(r.label, "value") else str(r.label)
            d["__label__"] = label.replace("ClientFileLabel.", "")
            # Marqueur pour debug/audit (drop avant training)
            d["__source__"] = (
                r.source.value if hasattr(r.source, "value") else str(r.source)
            )
            records.append(d)

        df = pd.DataFrame(records)
        print(f"      Total dossiers chargés : {len(df)}")

        # ── 2. Feedbacks fiables (override le label original) ──
        feedbacks = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.is_reliable == True,
        ).all()
        print(f"      Feedbacks fiables : {len(feedbacks)}")
        self.mlflow.log_metrics({"n_reliable_feedbacks": len(feedbacks)})

        if feedbacks:
            fb_records = []
            for fb in feedbacks:
                if not fb.override_context:
                    continue
                d = dict(fb.override_context)
                d["__label__"] = fb.advisor_decision.value
                d["__source__"] = "FEEDBACK"
                fb_records.append(d)

            if fb_records:
                df_fb = pd.DataFrame(fb_records)
                # Concat (feedbacks à la fin = priorité d'écrasement)
                df = pd.concat([df, df_fb], ignore_index=True)

        # Drop la colonne audit avant le training (pas une feature)
        if "__source__" in df.columns:
            df = df.drop(columns=["__source__"])

        return df

    # ========================================================
    # ÉTAPE 2 — Préparer features
    # ========================================================
    def _prepare_features(self, df: pd.DataFrame):
        y_raw = df["__label__"].copy()
        X = df.drop(columns=["__label__"], errors="ignore")

        X = encode_categorical(X)
        X = encode_booleans(X)
        X = handle_missing_values(X)
        X = create_derived_features(X)
        X = drop_unused_columns(X)

        y = y_raw.map(LABEL_MAP)
        return X, y

    # ========================================================
    # ÉTAPE 3 — Entraîner XGBoost
    # ========================================================
    def _train_model(self, X: pd.DataFrame, y: pd.Series):
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y,
        )

        class_counts = y_train.value_counts()
        total = len(y_train)
        sample_weights = y_train.map(
            lambda c: total / (len(class_counts) * class_counts[c])
        )

        model = XGBClassifier(**HYPERPARAMS)
        model.fit(X_train, y_train, sample_weight=sample_weights)

        y_pred = model.predict(X_test)
        metrics = {
            "accuracy":      float(accuracy_score(y_test, y_pred)),
            "f1_macro":      float(f1_score(y_test, y_pred, average="macro")),
            "precision":     float(precision_score(y_test, y_pred, average="macro")),
            "recall":        float(recall_score(y_test, y_pred, average="macro")),
            "test_samples":  int(len(y_test)),
            "train_samples": int(len(y_train)),
        }
        return model, metrics

    # ========================================================
    # ÉTAPE 4 — Récupérer modèle actif
    # ========================================================
    def _get_active_model(self) -> Optional[MLModelVersion]:
        return self.db.query(MLModelVersion).filter(
            MLModelVersion.model_type == ModelType.SCORING,
            MLModelVersion.is_active == True,
        ).first()

    # ========================================================
    # ÉTAPE 5 — Décider auto-approve
    # ========================================================
    def _should_auto_approve(
        self,
        metrics: Dict,
        current: Optional[MLModelVersion],
    ) -> bool:
        new_acc = metrics["accuracy"]
        if new_acc < MIN_ACCEPTABLE_ACCURACY:
            print(f"      REJET : accuracy {new_acc:.2%} sous le plancher "
                  f"{MIN_ACCEPTABLE_ACCURACY:.0%}")
            return False
        print(f"      AUTO-APPROVE : accuracy {new_acc:.2%} >= "
              f"{MIN_ACCEPTABLE_ACCURACY:.0%}")
        return True

    # ========================================================
    # Génération du nom de version
    # ========================================================
    def _generate_next_version(self) -> str:
        versions = self.db.query(MLModelVersion).filter(
            MLModelVersion.model_type == ModelType.SCORING,
        ).all()
        max_minor = 0
        for v in versions:
            try:
                parts = v.version.replace("v", "").split(".")
                if len(parts) >= 2 and parts[0] == "1":
                    max_minor = max(max_minor, int(parts[1]))
            except Exception:
                continue
        return f"1.{max_minor + 1}"

    # ========================================================
    # Sauvegarder le .pkl
    # ========================================================
    def _save_model_file(self, model, version: str) -> str:
        path = MODELS_DIR / f"xgboost_scorer_v{version}.pkl"
        joblib.dump(model, path)
        return str(path)

    # ========================================================
    # Sauvegarder en BDD
    # ========================================================
    def _save_to_db(
        self,
        version: str,
        metrics: Dict,
        file_path: str,
        feature_names: List[str],
        dataset_size: int,
        status: ModelVersionStatus,
        is_active: bool,
        trained_by: Optional[int],
        description: str,
        mlflow_run_id: Optional[str] = None,
    ) -> MLModelVersion:
        record = MLModelVersion(
            model_type            = ModelType.SCORING,
            version               = version,
            description           = description,
            training_dataset_size = dataset_size,
            metrics               = metrics,
            hyperparameters       = HYPERPARAMS,
            feature_names         = feature_names,
            file_path             = file_path,
            mlflow_run_id         = mlflow_run_id,
            is_active             = is_active,
            status                = status,
            trained_at            = datetime.utcnow(),
            trained_by            = trained_by,
            approved_at           = datetime.utcnow() if status == ModelVersionStatus.APPROVED else None,
            approved_by           = trained_by if status == ModelVersionStatus.APPROVED else None,
        )
        self.db.add(record)
        self.db.flush()
        return record