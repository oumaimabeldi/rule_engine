"""
Sprint 1B — Entraînement XGBoost
=================================

Entraîne un modèle XGBoost de classification 3 classes sur les
8 000 dossiers synthétiques.

Workflow :
  1. Préparation données (via prepare_features.py)
  2. Split train/test stratifié (80/20)
  3. Calcul des poids de classes (gestion déséquilibre)
  4. Entraînement XGBoost avec early stopping
  5. Évaluation (accuracy, classification report, matrice confusion)
  6. Top features importantes
  7. Sauvegarde du modèle (.pkl) + features (.json) + métriques (.json)

Usage :
    PYTHONPATH=/app python app/ai/train_xgboost.py
"""
from email import header
import os
import json
import pickle
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, classification_report,
    confusion_matrix, f1_score
)
from sklearn.utils.class_weight import compute_class_weight
import xgboost as xgb

from app.ai.prepare_features import prepare_dataset, LABEL_REVERSE


# ============================================================
# CONSTANTES
# ============================================================
MODEL_DIR     = "/app/app/ai/models"
MODEL_PATH    = f"{MODEL_DIR}/xgboost_scorer.pkl"
FEATURES_PATH = f"{MODEL_DIR}/feature_names.json"
METRICS_PATH  = f"{MODEL_DIR}/training_metrics.json"

os.makedirs(MODEL_DIR, exist_ok=True)


# ============================================================
# ÉTAPE 1 — SPLIT TRAIN/TEST
# ============================================================
def split_data(X, y):
    """
    Split stratifié 80/20.
    Stratify=y garantit la même distribution de labels dans train/test.
    """
    print("\n  Split train/test (80/20 stratifié)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )
    print(f"    Train : {len(X_train)} dossiers")
    print(f"    Test  : {len(X_test)} dossiers")

    # Vérifier que la distribution est préservée
    print(f"    Distribution train : {dict(pd.Series(y_train).value_counts().sort_index())}")
    print(f"    Distribution test  : {dict(pd.Series(y_test).value_counts().sort_index())}")

    return X_train, X_test, y_train, y_test


# ============================================================
# ÉTAPE 2 — POIDS DES CLASSES
# ============================================================
def compute_sample_weights(y_train):
    """
    Calcule les poids pour compenser le déséquilibre des classes.
    Sans ça, XGBoost favorise la classe majoritaire (ACCEPTED).
    """
    print("\n  Calcul des poids de classes...")
    classes = np.unique(y_train)
    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=y_train,
    )
    class_weight_map = dict(zip(classes, weights))

    for cls, w in class_weight_map.items():
        print(f"    {LABEL_REVERSE[cls]:10} : poids = {w:.3f}")

    # Appliquer les poids à chaque échantillon
    sample_weights = np.array([class_weight_map[y] for y in y_train])
    return sample_weights


# ============================================================
# ÉTAPE 3 — ENTRAÎNEMENT XGBOOST
# ============================================================
def train_xgboost(X_train, y_train, X_test, y_test, sample_weights):
    """
    Entraîne XGBoost avec hyperparamètres optimisés pour données
    financières tabulaires.
    """
    print("\n  Entraînement XGBoost...")

    model = xgb.XGBClassifier(
        # Architecture
        n_estimators=300,           # 300 arbres maximum
        max_depth=6,                # profondeur 6 → bon compromis
        learning_rate=0.05,         # learning rate faible → meilleure généralisation

        # Régularisation (évite overfitting)
        subsample=0.8,              # 80% des dossiers par arbre
        colsample_bytree=0.8,       # 80% des features par arbre
        min_child_weight=5,         # min 5 dossiers par feuille
        gamma=0.1,                  # seuil de gain minimum
        reg_alpha=0.1,              # régularisation L1
        reg_lambda=1.0,             # régularisation L2

        # Classification 3 classes
        objective="multi:softprob",
        num_class=3,
        eval_metric="mlogloss",

        # Performance
        random_state=42,
        n_jobs=-1,
        verbosity=0,

        # Early stopping
        early_stopping_rounds=20,
    )

    model.fit(
        X_train, y_train,
        sample_weight=sample_weights,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    n_trees = model.best_iteration + 1 if hasattr(model, "best_iteration") else 300
    print(f"    Arbres utilisés : {n_trees} (early stopping)")
    print(f"    ✅ Entraînement terminé")
    return model


# ============================================================
# ÉTAPE 4 — ÉVALUATION
# ============================================================
def evaluate_model(model, X_test, y_test):
    """Évalue le modèle sur le set de test."""
    print("\n  Évaluation du modèle...")

    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)

    # Accuracy globale
    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(y_test, y_pred, average="macro")
    f1_weighted = f1_score(y_test, y_pred, average="weighted")

    print(f"\n    Accuracy    : {acc:.4f}  ({acc*100:.1f}%)")
    print(f"    F1 macro    : {f1_macro:.4f}")
    print(f"    F1 weighted : {f1_weighted:.4f}")

    # Rapport détaillé par classe
    print("\n    Rapport de classification :")
    print(classification_report(
        y_test, y_pred,
        target_names=["REJECTED", "PENDING", "ACCEPTED"],
        digits=3,
    ))

    # Matrice de confusion
    print("    Matrice de confusion :")
    cm = confusion_matrix(y_test, y_pred)
    labels = ["REJECTED", "PENDING", "ACCEPTED"]

    header = "Reel / Predit"
    print(f"    {header:18}", end="")
    for l in labels:
        print(f"{l:>12}", end="")
    print()

    for i, row in enumerate(cm):
        print(f"    {labels[i]:18}", end="")
        for val in row:
            print(f"{val:>12}", end="")
        print()

    return {
        "accuracy": float(acc),
        "f1_macro": float(f1_macro),
        "f1_weighted": float(f1_weighted),
        "confusion_matrix": cm.tolist(),
        "n_test_samples": len(y_test),
    }


# ============================================================
# ÉTAPE 5 — TOP FEATURES IMPORTANTES
# ============================================================
def get_top_features(model, feature_names, top_n=20):
    """Retourne les N features les plus importantes."""
    print(f"\n  Top {top_n} features les plus importantes :")
    importances = model.feature_importances_
    feat_imp = sorted(
        zip(feature_names, importances),
        key=lambda x: x[1], reverse=True
    )

    top_features = []
    for i, (feat, imp) in enumerate(feat_imp[:top_n], 1):
        bar = "█" * int(imp * 250)
        print(f"    {i:2}. {feat:40} {imp:.4f}  {bar}")
        top_features.append({"feature": feat, "importance": float(imp)})

    return top_features


# ============================================================
# ÉTAPE 6 — SAUVEGARDE
# ============================================================
def save_model(model, feature_names, metrics, top_features):
    """Sauvegarde le modèle, les features et les métriques."""
    print(f"\n  Sauvegarde des artefacts...")

    # 1. Modèle binaire (.pkl)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    print(f"    ✅ Modèle : {MODEL_PATH}")

    # 2. Liste des features (.json)
    with open(FEATURES_PATH, "w") as f:
        json.dump(feature_names, f, indent=2)
    print(f"    ✅ Features : {FEATURES_PATH}")

    # 3. Métriques d'entraînement (.json)
    full_metrics = {
        "model_type": "XGBoost Classifier",
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "n_features": len(feature_names),
        **metrics,
        "top_20_features": top_features,
        "hyperparameters": {
            "n_estimators": 300,
            "max_depth": 6,
            "learning_rate": 0.05,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        },
    }
    with open(METRICS_PATH, "w") as f:
        json.dump(full_metrics, f, indent=2)
    print(f"    ✅ Métriques : {METRICS_PATH}")


# ============================================================
# MAIN
# ============================================================
def main():
    print("=" * 70)
    print("  SPRINT 1B — ENTRAÎNEMENT XGBOOST")
    print("=" * 70)

    # Étape 1 — Préparation des données
    X, y, feature_names = prepare_dataset(verbose=False)
    print(f"\n  Dataset préparé : {len(X)} dossiers × {len(feature_names)} features")

    # Étape 2 — Split train/test
    X_train, X_test, y_train, y_test = split_data(X, y)

    # Étape 3 — Poids des classes
    sample_weights = compute_sample_weights(y_train)

    # Étape 4 — Entraînement
    model = train_xgboost(X_train, y_train, X_test, y_test, sample_weights)

    # Étape 5 — Évaluation
    metrics = evaluate_model(model, X_test, y_test)

    # Étape 6 — Top features
    top_features = get_top_features(model, feature_names, top_n=20)

    # Étape 7 — Sauvegarde
    save_model(model, feature_names, metrics, top_features)

    print("\n" + "=" * 70)
    print(f"  ENTRAÎNEMENT TERMINÉ ✅")
    print(f"  Accuracy finale : {metrics['accuracy']*100:.1f}%")
    print(f"  Prochaine étape : SHAP (Sprint 1C)")
    print("=" * 70)


if __name__ == "__main__":
    main()