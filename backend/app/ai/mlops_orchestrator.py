"""
MLOps Orchestrator
==================
Coordonne les retrain :
  - XGBoost (modele de scoring) → ml_model_versions
  - Rule Learning (Decision Tree) → rule_suggestions

Les deux peuvent etre lances :
  - Manuellement (admin clique sur "Run MLOps")
  - Automatiquement (cron quotidien)

Strategie :
  - On lance les 2 en sequence (pas parallele, evite contention BDD)
  - Si l'un echoue, l'autre continue
  - Retourne un rapport complet
"""
from typing import Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.ai.retrain_service import RetrainService
from app.ai.rule_learning.rule_learning_service import RuleLearningService
from app.models.advisor_feedback import OverrideType


class MLOpsOrchestrator:
    """Orchestre les deux pipelines de retrain."""

    def __init__(self, db: Session):
        self.db = db
        self.xgboost_service       = RetrainService(db)
        self.rule_learning_service = RuleLearningService(db)

    def run_full_mlops(
        self,
        triggered_by_user_id: Optional[int] = None,
        description: str = "MLOps run complet",
        run_xgboost: bool = True,
        run_rule_learning: bool = True,
        rule_learning_min_confidence: float = 0.70,
        rule_learning_min_support: int = 3,
    ) -> Dict:
        """
        Lance les 2 retrains en sequence.
        Si un echoue, l'autre continue.
        """
        started_at = datetime.utcnow()

        print("\n" + "=" * 70)
        print("  MLOPS ORCHESTRATOR — FULL RUN")
        print("=" * 70)
        print(f"  XGBoost retrain    : {run_xgboost}")
        print(f"  Rule Learning      : {run_rule_learning}")
        print("=" * 70)

        results = {
            "started_at":     started_at.isoformat(),
            "xgboost":        None,
            "rule_learning":  None,
            "errors":         [],
        }

        # ─── PHASE 1 — XGBoost retrain ───────────────────────
        if run_xgboost:
            print("\n  PHASE 1/2 — XGBoost retrain")
            print("  " + "─" * 50)
            try:
                results["xgboost"] = self.xgboost_service.run_retrain(
                    triggered_by_user_id = triggered_by_user_id,
                    description          = description + " (XGBoost)",
                )
            except Exception as e:
                error = f"XGBoost retrain failed: {str(e)}"
                print(f"  ERREUR : {error}")
                results["errors"].append(error)
                results["xgboost"] = {"status": "failed", "error": str(e)}
        else:
            results["xgboost"] = {"status": "skipped"}

        # ─── PHASE 2 — Rule Learning ─────────────────────────
        if run_rule_learning:
            print("\n  PHASE 2/2 — Rule Learning (Decision Tree + LLM)")
            print("  " + "─" * 50)

            # On lance les 2 types d'overrides : POSITIVE et NEGATIVE
            rule_results = {
                "positive": None,
                "negative": None,
            }

            for override_type in [OverrideType.POSITIVE, OverrideType.NEGATIVE]:
                try:
                    print(f"\n  -> Rule Learning {override_type.value}")
                    res = self.rule_learning_service.run_learning_pipeline(
                        override_type  = override_type,
                        min_confidence = rule_learning_min_confidence,
                        min_support    = rule_learning_min_support,
                    )
                    rule_results[override_type.value.lower()] = res
                except Exception as e:
                    error = f"Rule Learning {override_type.value} failed: {str(e)}"
                    print(f"  ERREUR : {error}")
                    results["errors"].append(error)
                    rule_results[override_type.value.lower()] = {
                        "status": "failed",
                        "error":  str(e),
                    }

            # Total des suggestions creees
            total_suggestions = sum(
                (r or {}).get("n_suggestions", 0)
                for r in rule_results.values()
            )

            results["rule_learning"] = {
                "status":             "success" if total_suggestions > 0 else "no_new_suggestions",
                "total_suggestions":  total_suggestions,
                "positive":           rule_results["positive"],
                "negative":           rule_results["negative"],
            }
        else:
            results["rule_learning"] = {"status": "skipped"}

        # ─── Rapport final ───────────────────────────────────
        finished_at = datetime.utcnow()
        duration = (finished_at - started_at).total_seconds()

        results["finished_at"] = finished_at.isoformat()
        results["duration_seconds"] = round(duration, 2)
        results["overall_status"] = (
            "failed" if len(results["errors"]) == 2
            else "partial" if results["errors"]
            else "success"
        )

        print("\n" + "=" * 70)
        print(f"  MLOPS RUN TERMINE")
        print(f"  Statut global : {results['overall_status']}")
        print(f"  Duree         : {duration:.1f}s")
        if results["errors"]:
            print(f"  Erreurs       : {len(results['errors'])}")
            for err in results["errors"]:
                print(f"    - {err}")
        print("=" * 70)

        return results

    # ========================================================
    # STATS GLOBALES MLOps
    # ========================================================
    def get_mlops_status(self) -> Dict:
        """Etat global du systeme MLOps pour dashboard."""
        from app.models.ml_model_version import (
            MLModelVersion, ModelVersionStatus,
        )
        from app.models.rule_suggestion import (
            RuleSuggestion, SuggestionStatus,
        )
        from app.models.ml_prediction import ModelType
        from app.models.advisor_feedback import AdvisorFeedback

        # Modele actif
        active_model = self.db.query(MLModelVersion).filter(
            MLModelVersion.model_type == ModelType.SCORING,
            MLModelVersion.is_active  == True,
        ).first()

        # Versions par statut
        n_versions_pending = self.db.query(MLModelVersion).filter(
            MLModelVersion.status == ModelVersionStatus.PENDING,
        ).count()
        n_versions_total = self.db.query(MLModelVersion).filter(
            MLModelVersion.model_type == ModelType.SCORING,
        ).count()

        # Suggestions par statut
        n_suggestions_pending = self.db.query(RuleSuggestion).filter(
            RuleSuggestion.status == SuggestionStatus.PENDING,
        ).count()
        n_suggestions_total = self.db.query(RuleSuggestion).count()

        # Feedbacks fiables non utilises
        n_feedbacks_unused = self.db.query(AdvisorFeedback).filter(
            AdvisorFeedback.is_reliable        == True,
            AdvisorFeedback.used_for_training  == False,
        ).count()

        return {
            "active_model": {
                "version":  active_model.version if active_model else None,
                "accuracy": (active_model.metrics or {}).get("accuracy") if active_model else None,
                "trained_at": active_model.trained_at.isoformat() if active_model else None,
            } if active_model else None,
            "model_versions": {
                "total":   n_versions_total,
                "pending": n_versions_pending,
            },
            "rule_suggestions": {
                "total":   n_suggestions_total,
                "pending": n_suggestions_pending,
            },
            "feedbacks": {
                "unused_for_training": n_feedbacks_unused,
            },
            "needs_attention": (
                n_versions_pending > 0 or
                n_suggestions_pending > 0
            ),
        }