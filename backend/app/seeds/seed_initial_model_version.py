"""
Initialise la version v1.0 du modele XGBoost en BDD.
A executer UNE SEULE FOIS pour enregistrer le modele existant.

Usage :
    PYTHONPATH=/app python app/seeds/seed_initial_model_version.py
"""
import json
from pathlib import Path
from datetime import datetime

from app.core.database import SessionLocal
from app.models.ml_model_version import (
    MLModelVersion, ModelVersionStatus,
)
from app.models.ml_prediction import ModelType


MODELS_DIR = Path("/app/app/ai/models")
METRICS_FILE = MODELS_DIR / "training_metrics.json"
FEATURES_FILE = MODELS_DIR / "feature_names.json"
PKL_FILE = MODELS_DIR / "xgboost_scorer.pkl"


def main():
    print("=" * 60)
    print("  INITIALISATION VERSION v1.0 EN BDD")
    print("=" * 60)

    db = SessionLocal()

    # Verifier si v1.0 existe deja
    existing = db.query(MLModelVersion).filter(
        MLModelVersion.version == "v1.0"
    ).first()
    if existing:
        print(f"  v1.0 existe deja en BDD (id={existing.id})")
        db.close()
        return

    # Charger les metriques
    if not METRICS_FILE.exists():
        print(f"  ERREUR : {METRICS_FILE} introuvable")
        return
    with open(METRICS_FILE) as f:
        metrics = json.load(f)
    print(f"  Metriques chargees : accuracy={metrics.get('accuracy', '?'):.4f}")

    # Charger les features
    feature_names = []
    if FEATURES_FILE.exists():
        with open(FEATURES_FILE) as f:
            feature_names = json.load(f)
    print(f"  Features : {len(feature_names)}")

    # Creer la ligne
    version = MLModelVersion(
        model_type            = ModelType.SCORING,
        version               = "v1.0",
        description           = "Modele initial entraine sur 8000 dossiers synthetiques",
        training_dataset_size = 8000,
        metrics               = metrics,
        hyperparameters       = {
            "n_estimators":  300,
            "max_depth":     6,
            "learning_rate": 0.05,
            "class_weight":  "balanced",
        },
        feature_names         = feature_names,
        file_path             = str(PKL_FILE),
        is_active             = True,
        status                = ModelVersionStatus.APPROVED,
        trained_at            = datetime.utcnow(),
        approved_at           = datetime.utcnow(),
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    print(f"\n  OK v1.0 inseree avec id={version.id}")
    print(f"     is_active = {version.is_active}")
    print(f"     status    = {version.status.value}")
    print("=" * 60)

    db.close()


if __name__ == "__main__":
    main()