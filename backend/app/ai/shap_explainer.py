"""
Sprint 1C — SHAP Explainer
==========================

Génère des explications interprétables pour les prédictions XGBoost.

3 fonctionnalités :
  1. explain_one(model, features) : explication LOCALE pour 1 dossier
                                     → utilisé par l'endpoint /ai/score
  2. compute_global_importance() : importance GLOBALE moyenne
                                    → utilisé pour le dashboard CEO
  3. save_global_explanations() : sauvegarde JSON pour réutilisation

Usage :
    PYTHONPATH=/app python app/ai/shap_explainer.py
"""
import os
import json
import pickle
from typing import Dict, List
import numpy as np
import pandas as pd
import shap

from app.ai.prepare_features import prepare_dataset, LABEL_REVERSE


# ============================================================
# CONSTANTES
# ============================================================
MODEL_DIR     = "/app/app/ai/models"
MODEL_PATH    = f"{MODEL_DIR}/xgboost_scorer.pkl"
FEATURES_PATH = f"{MODEL_DIR}/feature_names.json"
SHAP_GLOBAL_PATH = f"{MODEL_DIR}/shap_global_importance.json"


# ============================================================
# CHARGEMENT DU MODÈLE
# ============================================================
def load_model_and_features():
    """Charge le modèle XGBoost et la liste des features."""
    with open(MODEL_PATH, "rb") as f:
        model = pickle.load(f)
    with open(FEATURES_PATH) as f:
        feature_names = json.load(f)
    return model, feature_names


# ============================================================
# CRÉATION DE L'EXPLAINER
# ============================================================
def create_explainer(model):
    """
    Crée l'explainer SHAP pour XGBoost.
    TreeExplainer est optimisé pour les modèles à arbres (XGBoost, LightGBM).
    Beaucoup plus rapide que KernelExplainer.
    """
    return shap.TreeExplainer(model)


# ============================================================
# FONCTION 1 — EXPLICATION LOCALE (1 DOSSIER)
# ============================================================
def explain_one(
    explainer,
    model,
    features_df: pd.DataFrame,
    feature_names: List[str],
    top_n: int = 5,
) -> Dict:
    """
    Explique la prédiction pour 1 dossier.

    Args:
        explainer    : objet SHAP TreeExplainer
        model        : modèle XGBoost (pour predict_proba)
        features_df  : DataFrame d'1 ligne (1 dossier)
        feature_names: noms des colonnes
        top_n        : nombre de features à retourner

    Returns:
        Dict avec :
            - predicted_class : 0=REJECTED, 1=PENDING, 2=ACCEPTED
            - predicted_label : "ACCEPTED" / "PENDING" / "REJECTED"
            - probabilities   : {ACCEPTED: 0.85, PENDING: 0.10, REJECTED: 0.05}
            - top_positive    : features qui ont POUSSÉ vers cette décision
            - top_negative    : features qui ont POUSSÉ CONTRE cette décision
            - base_value      : score de base (moyenne)
    """
    # Calculer les valeurs SHAP pour ce dossier
    shap_values = explainer.shap_values(features_df)

    # Prédiction via le modèle XGBoost (pas via explainer)
    proba    = model.predict_proba(features_df)[0]
    pred_cls = int(np.argmax(proba))
    pred_lbl = LABEL_REVERSE[pred_cls]

    # Pour la classe prédite, récupérer les valeurs SHAP
    if isinstance(shap_values, list):
        # Anciennes versions SHAP : retourne une liste de arrays
        shap_for_class = shap_values[pred_cls][0]
        base_value = explainer.expected_value[pred_cls]
    elif len(shap_values.shape) == 3:
        # Nouvelles versions : array 3D (n_samples, n_features, n_classes)
        shap_for_class = shap_values[0, :, pred_cls]
        if isinstance(explainer.expected_value, (list, np.ndarray)):
            base_value = explainer.expected_value[pred_cls]
        else:
            base_value = explainer.expected_value
    else:
        # Binary case (fallback)
        shap_for_class = shap_values[0]
        base_value = explainer.expected_value

    # Associer feature_name + valeur SHAP + valeur de la feature
    contributions = []
    for i, feat in enumerate(feature_names):
        contributions.append({
            "feature":      feat,
            "value":        float(features_df.iloc[0, i]),
            "shap_value":   float(shap_for_class[i]),
        })

    # Top features positives (qui poussent vers la classe prédite)
    positive = sorted(
        [c for c in contributions if c["shap_value"] > 0],
        key=lambda x: x["shap_value"], reverse=True
    )[:top_n]

    # Top features négatives (qui poussent contre)
    negative = sorted(
        [c for c in contributions if c["shap_value"] < 0],
        key=lambda x: x["shap_value"]
    )[:top_n]

    return {
        "predicted_class": pred_cls,
        "predicted_label": pred_lbl,
        "probabilities": {
            "REJECTED": float(proba[0]),
            "PENDING":  float(proba[1]),
            "ACCEPTED": float(proba[2]),
        },
        "base_value": float(base_value),
        "top_positive": positive,
        "top_negative": negative,
    }


# ============================================================
# FONCTION 2 — IMPORTANCE GLOBALE
# ============================================================
def compute_global_importance(
    explainer,
    X: pd.DataFrame,
    feature_names: List[str],
    sample_size: int = 1000,
) -> List[Dict]:
    """
    Calcule l'importance globale des features sur un échantillon.

    Plus précis que feature_importances_ classique car prend en compte
    les interactions entre features.
    """
    print(f"\n  Calcul SHAP global sur {sample_size} dossiers...")

    X_sample = X.sample(n=min(sample_size, len(X)), random_state=42)

    shap_values = explainer.shap_values(X_sample)

    # Importance moyenne = moyenne des valeurs absolues
    if isinstance(shap_values, list):
        # Moyenne sur toutes les classes
        mean_abs = np.mean(
            [np.abs(sv).mean(axis=0) for sv in shap_values], axis=0
        )
    elif len(shap_values.shape) == 3:
        # 3D : moyenne sur classes ET dossiers
        mean_abs = np.abs(shap_values).mean(axis=(0, 2))
    else:
        mean_abs = np.abs(shap_values).mean(axis=0)

    importance_dict = [
        {"feature": feat, "importance": float(imp)}
        for feat, imp in zip(feature_names, mean_abs)
    ]
    importance_dict.sort(key=lambda x: x["importance"], reverse=True)

    return importance_dict


# ============================================================
# FONCTION 3 — AFFICHAGE LISIBLE
# ============================================================
def print_explanation(explanation: Dict):
    """Affiche une explication SHAP de manière lisible."""
    print("\n" + "=" * 60)
    print(f"  PRÉDICTION : {explanation['predicted_label']}")
    print(f"  Probabilités :")
    for lbl, prob in explanation["probabilities"].items():
        bar = "█" * int(prob * 30)
        print(f"    {lbl:10} : {prob*100:5.1f}%  {bar}")

    print(f"\n  Score de base : {explanation['base_value']:.3f}")
    print(f"\n  ✅ Top features POSITIVES (qui ont poussé vers {explanation['predicted_label']}) :")
    for c in explanation["top_positive"]:
        print(f"    + {c['feature']:40} = {c['value']:>10.2f}   "
              f"(impact +{c['shap_value']:.3f})")

    if explanation["top_negative"]:
        print(f"\n  ⚠️  Top features NÉGATIVES (qui ont poussé contre) :")
        for c in explanation["top_negative"]:
            print(f"    - {c['feature']:40} = {c['value']:>10.2f}   "
                  f"(impact {c['shap_value']:.3f})")
    print("=" * 60)


# ============================================================
# MAIN — TEST COMPLET
# ============================================================
def main():
    print("=" * 70)
    print("  SPRINT 1C — SHAP EXPLAINER")
    print("=" * 70)

    # Étape 1 — Charger modèle et données
    print("\n  Chargement du modèle XGBoost...")
    model, feature_names = load_model_and_features()
    print(f"    ✅ Modèle chargé : {len(feature_names)} features")

    print("\n  Préparation des données...")
    X, y, _ = prepare_dataset(verbose=False)
    print(f"    ✅ {len(X)} dossiers prêts")

    # Étape 2 — Créer l'explainer
    print("\n  Création de l'explainer SHAP...")
    explainer = create_explainer(model)
    print(f"    ✅ TreeExplainer créé")

    # Étape 3 — Importance GLOBALE
    global_importance = compute_global_importance(
        explainer, X, feature_names, sample_size=500
    )

    print(f"\n  TOP 15 features les plus influentes (SHAP global) :")
    for i, item in enumerate(global_importance[:15], 1):
        bar = "█" * int(item["importance"] * 50)
        print(f"    {i:2}. {item['feature']:40} {item['importance']:.4f}  {bar}")

    # Sauvegarder
    with open(SHAP_GLOBAL_PATH, "w") as f:
        json.dump(global_importance, f, indent=2)
    print(f"\n    ✅ Importance globale sauvegardée : {SHAP_GLOBAL_PATH}")

    # Étape 4 — Explication LOCALE (3 exemples)
    print("\n  " + "=" * 60)
    print("  EXEMPLES D'EXPLICATIONS LOCALES")
    print("  " + "=" * 60)

    # Exemple 1 : un dossier ACCEPTED
    idx_accepted = y[y == 2].index[0]
    print(f"\n  📋 EXEMPLE 1 — Dossier ACCEPTED (index {idx_accepted})")
    exp1 = explain_one(
        explainer, model, X.iloc[[idx_accepted]], feature_names, top_n=5
    )
    print_explanation(exp1)

    # Exemple 2 : un dossier REJECTED
    idx_rejected = y[y == 0].index[0]
    print(f"\n  📋 EXEMPLE 2 — Dossier REJECTED (index {idx_rejected})")
    exp2 = explain_one(
        explainer, model, X.iloc[[idx_rejected]], feature_names, top_n=5
    )
    print_explanation(exp2)

    # Exemple 3 : un dossier PENDING
    idx_pending = y[y == 1].index[0]
    print(f"\n  📋 EXEMPLE 3 — Dossier PENDING (index {idx_pending})")
    exp3 = explain_one(
        explainer, model, X.iloc[[idx_pending]], feature_names, top_n=5
    )
    print_explanation(exp3)

    print("\n" + "=" * 70)
    print("  SHAP EXPLAINER PRÊT ✅")
    print("  Prochaine étape : Endpoint /ai/score (Sprint 1D)")
    print("=" * 70)


if __name__ == "__main__":
    main()