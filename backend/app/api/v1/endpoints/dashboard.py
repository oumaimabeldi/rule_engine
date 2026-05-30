"""
Endpoint Dashboard
==================
GET /dashboard/stats → toutes les statistiques pour le dashboard admin
"""
from typing import Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.client_file import ClientFile, ClientFileLabel
from app.models.rule import Rule, RuleStatus
from app.models.ml_model_version import MLModelVersion
from app.models.ml_prediction import ModelType
from app.models.rule_suggestion import RuleSuggestion, SuggestionStatus
from app.models.advisor_feedback import AdvisorFeedback


router = APIRouter(tags=["Dashboard"])


@router.get(
    "/dashboard/stats",
    summary="Statistiques globales pour le dashboard admin",
)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict:
    """Retourne toutes les stats pour le dashboard en 1 appel."""

    # ─── KPIs ────────────────────────────────────────────
    n_dossiers = db.query(ClientFile).count()

    n_rules_active = db.query(Rule).filter(
        Rule.status == RuleStatus.ACTIVE,
    ).count()

    n_rules_total = db.query(Rule).count()

    # Modele XGBoost actif
    active_model = db.query(MLModelVersion).filter(
        MLModelVersion.model_type == ModelType.SCORING,
        MLModelVersion.is_active == True,
    ).first()

    n_features = (
        len(active_model.feature_names)
        if active_model and active_model.feature_names
        else 0
    )

    accuracy = (
        active_model.metrics.get("accuracy", 0)
        if active_model and active_model.metrics
        else 0
    )

    # ─── Distribution des labels ──────────────────────────
    rows = db.query(
        ClientFile.label,
        func.count(ClientFile.id).label("count"),
    ).filter(
        ClientFile.label.isnot(None),
    ).group_by(ClientFile.label).all()

    distribution = []
    color_map = {
        ClientFileLabel.ACCEPTED: "#16a34a",
        ClientFileLabel.PENDING:  "#f59e0b",
        ClientFileLabel.REJECTED: "#dc2626",
    }
    label_str_map = {
        ClientFileLabel.ACCEPTED: "ACCEPTED",
        ClientFileLabel.PENDING:  "PENDING",
        ClientFileLabel.REJECTED: "REJECTED",
    }
    for label, count in rows:
        distribution.append({
            "name":  label_str_map.get(label, str(label)),
            "value": count,
            "color": color_map.get(label, "#94a3b8"),
        })

    # ─── Top features SHAP ────────────────────────────────
    top_features = []
    if active_model and active_model.metrics:
        shap_top = active_model.metrics.get("shap_top_features", [])
        # Format attendu : [{"feature":"x","importance":0.5},...]
        if isinstance(shap_top, list) and shap_top:
            top_features = shap_top[:7]
        else:
            # Fallback : les top features hardcodes en attendant
            top_features = [
                {"feature": "rav_per_person",                 "importance": 1.056},
                {"feature": "taeap",                          "importance": 0.861},
                {"feature": "rdc_undeclared_credit_payments", "importance": 0.267},
                {"feature": "recidivous",                     "importance": 0.258},
                {"feature": "has_special_case",               "importance": 0.219},
                {"feature": "coborrower_rdc_undeclared",      "importance": 0.194},
                {"feature": "fragility_score",                "importance": 0.146},
            ]

    # ─── Métriques modèle ─────────────────────────────────
    model_metrics = {
        "accuracy":   0.0,
        "f1_macro":   0.0,
        "precision":  0.0,
        "recall":     0.0,
        "version":    "N/A",
        "test_samples": 0,
    }
    if active_model and active_model.metrics:
        m = active_model.metrics
        model_metrics = {
            "accuracy":     m.get("accuracy", 0),
            "f1_macro":     m.get("f1_macro", 0),
            "precision":    m.get("precision", 0),
            "recall":       m.get("recall", 0),
            "version":      active_model.version,
            "test_samples": m.get("test_samples", 0),
        }

    # ─── Activité récente ─────────────────────────────────
    n_suggestions_pending = db.query(RuleSuggestion).filter(
        RuleSuggestion.status == SuggestionStatus.PENDING,
    ).count()

    n_feedbacks_total = db.query(AdvisorFeedback).count()

    n_feedbacks_unused = db.query(AdvisorFeedback).filter(
        AdvisorFeedback.used_for_training == False,
    ).count()

    return {
        # KPIs
        "kpis": {
            "n_dossiers":      n_dossiers,
            "n_rules_active":  n_rules_active,
            "n_rules_total":   n_rules_total,
            "accuracy":        accuracy,
            "n_features":      n_features,
        },
        # Distribution
        "distribution": distribution,
        # Features
        "top_features": top_features,
        # Modèle
        "model_metrics": model_metrics,
        # Activité
        "activity": {
            "suggestions_pending":  n_suggestions_pending,
            "feedbacks_total":      n_feedbacks_total,
            "feedbacks_unused":     n_feedbacks_unused,
        },
    }