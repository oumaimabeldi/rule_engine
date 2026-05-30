"""
Rule Learning Service avec MLflow Tracking
============================================
Orchestre tout le pipeline de Rule Learning + tracking MLflow.
"""
import numpy as np
from typing import List, Dict
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.advisor_feedback import AdvisorFeedback, OverrideType
from app.models.rule_suggestion import (
    RuleSuggestion, SuggestionStatus, RuleSuggestionCategory,
)

from app.ai.rule_learning.feedback_analyzer import FeedbackAnalyzer
from app.ai.rule_learning.pattern_extractor import (
    PatternExtractor, ExtractedPattern,
)
from app.ai.rule_learning.rule_formulator import RuleFormulator
from app.ai.rule_learning.backtester     import Backtester
from app.services.mlflow_tracker import MLflowTracker


SOURCE_MODEL_VERSION = "xgboost-v1.0"

MIN_FEEDBACKS  = 10
MIN_CONFIDENCE = 0.70
MIN_SUPPORT    = 3


class RuleLearningService:
    """Orchestre le pipeline complet de Rule Learning + MLflow."""

    def __init__(self, db: Session):
        self.db = db
        self.analyzer    = FeedbackAnalyzer(db)
        self.extractor   = PatternExtractor(max_depth=4, min_samples_leaf=5)
        self.formulator  = RuleFormulator(use_llm=True)
        self.backtester  = Backtester(db)
        self.mlflow      = MLflowTracker(experiment_name="rule-learning")

    # --------------------------------------------------------
    # MÉTHODE PRINCIPALE
    # --------------------------------------------------------
    def run_learning_pipeline(
        self,
        override_type: OverrideType = OverrideType.POSITIVE,
        min_confidence: float = MIN_CONFIDENCE,
        min_support: int = MIN_SUPPORT,
    ) -> Dict:
        """Lance le pipeline complet de rule learning avec MLflow."""
        print("\n" + "=" * 60)
        print("  RULE LEARNING PIPELINE (avec MLflow)")
        print("=" * 60)
        print(f"  Type d override : {override_type.value}")
        print(f"  Confiance min   : {min_confidence:.0%}")
        print(f"  Support min     : {min_support}")
        print("=" * 60)

        with self.mlflow.start_run(
            run_name = f"rule_learning_{override_type.value}",
            tags     = {
                "model_type":    "decision_tree",
                "override_type": override_type.value,
                "min_confidence": str(min_confidence),
                "min_support":    str(min_support),
            },
        ) as mlflow_run_id:

            # Log params
            self.mlflow.log_params({
                "override_type":   override_type.value,
                "min_confidence":  min_confidence,
                "min_support":     min_support,
                "tree_max_depth":  4,
                "tree_min_samples_leaf": 5,
            })

            # ─── ÉTAPE 1 — Chargement feedbacks ──────────
            print("\n  [1/5] Chargement des feedbacks...")
            df = self.analyzer.load_feedbacks(
                override_type=None,
                min_feedbacks=MIN_FEEDBACKS,
            )

            if df.empty:
                return {
                    "status":        "no_data",
                    "message":       "Pas assez de feedbacks en BDD",
                    "n_patterns":    0,
                    "n_suggestions": 0,
                    "mlflow_run_id": mlflow_run_id,
                }

            self.mlflow.log_metrics({"n_feedbacks_loaded": len(df)})

            # ─── ÉTAPE 2 — Préparation features ──────────
            print("\n  [2/5] Preparation des features...")
            X, y = self.analyzer.prepare_features_for_learning(
                df,
                target_override_type=override_type,
            )
            print(f"      X : {X.shape}  y : {y.shape}")
            print(f"      Distribution : CIBLE={int(y.sum())} / "
                  f"AUTRE={int((y == 0).sum())}")

            self.mlflow.log_metrics({
                "n_samples":     X.shape[0],
                "n_features":    X.shape[1],
                "n_target":      int(y.sum()),
                "n_other":       int((y == 0).sum()),
            })

            if y.sum() < min_support:
                return {
                    "status":        "no_positive_cases",
                    "message":       f"Pas assez de cas {override_type.value}",
                    "n_patterns":    0,
                    "n_suggestions": 0,
                    "mlflow_run_id": mlflow_run_id,
                }

            # ─── ÉTAPE 3 — Extraction patterns ───────────
            print("\n  [3/5] Extraction des patterns (Decision Tree)...")
            tree_accuracy = self.extractor.fit(X, y)
            self.mlflow.log_metrics({
                "tree_accuracy": float(tree_accuracy),
            })

            patterns = self.extractor.extract_patterns(
                X, y,
                min_confidence=min_confidence,
                min_support=min_support,
            )

            self.mlflow.log_metrics({"n_patterns_extracted": len(patterns)})

            if not patterns:
                return {
                    "status":        "no_patterns",
                    "message":       "Aucun pattern significatif trouve",
                    "n_patterns":    0,
                    "n_suggestions": 0,
                    "mlflow_run_id": mlflow_run_id,
                }

            # ─── ÉTAPE 4 — Formulation + Backtest ────────
            print(f"\n  [4/5] Formulation + Backtest pour {len(patterns)} patterns...")
            suggestions_created = []
            context_reasons = " ; ".join(
                df["advisor_reason"].dropna().unique()[:5]
            )

            for i, pattern in enumerate(patterns, 1):
                print(f"\n      Pattern {i}/{len(patterns)} :")
                print(f"      -> {pattern.description}")
                print(f"      -> Confiance {pattern.confidence:.0%} "
                      f"Support {pattern.support}")

                # 4a — Formuler la règle
                rule_text = self.formulator.formulate(
                    pattern,
                    override_type=override_type.value,
                    context=context_reasons,
                )

                # 4b — Backtester
                new_label = (
                    "ACCEPTED" if override_type == OverrideType.POSITIVE
                    else "REJECTED"
                )
                backtest = self.backtester.evaluate_condition(
                    pattern.condition,
                    new_label=new_label,
                )

                # Log metrics du pattern dans MLflow
                self.mlflow.log_metrics({
                    f"pattern_{i}_confidence":   pattern.confidence,
                    f"pattern_{i}_support":      pattern.support,
                    f"pattern_{i}_coverage":     pattern.coverage,
                    f"pattern_{i}_n_affected":   backtest.get("n_affected", 0),
                })

                # 4c — Insérer la suggestion
                suggestion = self._create_suggestion(
                    pattern=pattern,
                    rule_text=rule_text,
                    backtest=backtest,
                    override_type=override_type,
                )
                suggestions_created.append(suggestion)

            # ─── ÉTAPE 5 — Marquer feedbacks comme utilisés ──
            print(f"\n  [5/5] Marquage des feedbacks comme utilises...")
            self._mark_feedbacks_used(df["feedback_id"].tolist())

            self.db.commit()

            # Log final dans MLflow
            self.mlflow.log_metrics({
                "n_suggestions_created": len(suggestions_created),
            })

            # Sauvegarder les details des patterns en artifact
            patterns_summary = [
                {
                    "description": p.description,
                    "confidence":  float(p.confidence),
                    "support":     int(p.support),
                    "coverage":    float(p.coverage),
                }
                for p in patterns
            ]
            self.mlflow.log_dict(
                {"patterns": patterns_summary},
                "patterns.json",
            )

            print("\n" + "=" * 60)
            print(f"  OK {len(suggestions_created)} suggestions creees")
            if mlflow_run_id:
                print(f"     MLflow run : {self.mlflow.get_run_url(mlflow_run_id)}")
            print("=" * 60)

            return {
                "status":         "success",
                "message":        f"{len(suggestions_created)} suggestions creees",
                "n_feedbacks":    len(df),
                "n_patterns":     len(patterns),
                "n_suggestions":  len(suggestions_created),
                "suggestion_ids": [s.id for s in suggestions_created],
                "mlflow_run_id":  mlflow_run_id,
            }

    # --------------------------------------------------------
    # CRÉATION SUGGESTION
    # --------------------------------------------------------
    def _create_suggestion(
        self,
        pattern: ExtractedPattern,
        rule_text: dict,
        backtest: dict,
        override_type: OverrideType,
    ) -> RuleSuggestion:
        category = (
            RuleSuggestionCategory.ELIGIBILITY
            if override_type == OverrideType.POSITIVE
            else RuleSuggestionCategory.ANOMALY
        )

        suggestion = RuleSuggestion(
            name              = str(rule_text["name"])[:255],
            category          = category,
            description       = str(rule_text["description"])[:1000],
            suggested_logic   = self._to_python_types(pattern.condition),
            support           = int(pattern.support),
            confidence        = float(pattern.confidence),
            coverage          = float(pattern.coverage),
            llm_explanation   = str(rule_text["llm_explanation"])[:2000],
            backtest_result   = self._to_python_types(backtest),
            source_model_version = SOURCE_MODEL_VERSION,
            status            = SuggestionStatus.PENDING,
        )

        self.db.add(suggestion)
        self.db.flush()
        return suggestion

    @staticmethod
    def _to_python_types(obj):
        if isinstance(obj, dict):
            return {
                k: RuleLearningService._to_python_types(v)
                for k, v in obj.items()
            }
        if isinstance(obj, list):
            return [RuleLearningService._to_python_types(v) for v in obj]
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return obj

    # --------------------------------------------------------
    # MARQUAGE FEEDBACKS UTILISÉS
    # --------------------------------------------------------
    def _mark_feedbacks_used(self, feedback_ids: list):
        for fb_id in feedback_ids:
            fb = self.db.query(AdvisorFeedback).filter(
                AdvisorFeedback.id == fb_id
            ).first()
            if fb:
                fb.used_for_training = True
                fb.used_at = datetime.utcnow()

    # --------------------------------------------------------
    # STATS DASHBOARD
    # --------------------------------------------------------
    def get_pipeline_stats(self) -> Dict:
        feedback_stats = self.analyzer.get_stats()

        n_pending = self.db.query(RuleSuggestion).filter(
            RuleSuggestion.status == SuggestionStatus.PENDING
        ).count()
        n_approved = self.db.query(RuleSuggestion).filter(
            RuleSuggestion.status == SuggestionStatus.APPROVED
        ).count()
        n_rejected = self.db.query(RuleSuggestion).filter(
            RuleSuggestion.status == SuggestionStatus.REJECTED
        ).count()

        return {
            "feedbacks":   feedback_stats,
            "suggestions": {
                "pending":  n_pending,
                "approved": n_approved,
                "rejected": n_rejected,
            },
            "model_version": SOURCE_MODEL_VERSION,
        }