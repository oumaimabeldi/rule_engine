"""
Pattern Extractor
=================
Decision Tree → extrait des patterns lisibles.
"""
import json
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score


@dataclass
class ExtractedPattern:
    condition: dict
    description: str
    support:    int
    confidence: float
    coverage:   float
    tree_path:  str


class PatternExtractor:
    """Decision Tree pour extraire des patterns."""

    def __init__(self, max_depth: int = 4, min_samples_leaf: int = 5):
        self.max_depth        = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.model: Optional[DecisionTreeClassifier] = None
        self.feature_names: List[str] = []

    def fit(self, X: pd.DataFrame, y: pd.Series) -> float:
        self.feature_names = X.columns.tolist()

        if len(X) >= 20:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
        else:
            X_train, X_test = X, X
            y_train, y_test = y, y

        self.model = DecisionTreeClassifier(
            max_depth=self.max_depth,
            min_samples_leaf=self.min_samples_leaf,
            class_weight="balanced",
            random_state=42,
        )
        self.model.fit(X_train, y_train)

        acc = accuracy_score(y_test, self.model.predict(X_test))
        print(f"  Decision Tree accuracy : {acc:.2%}")
        print(f"  Profondeur reelle : {self.model.get_depth()}")
        return float(acc)

    def extract_patterns(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        min_confidence: float = 0.70,
        min_support: int = 3,
    ) -> List[ExtractedPattern]:
        """
        Extrait les patterns (feuilles) qui prédisent la classe 1 (CIBLE)
        avec une confiance suffisante.
        """
        if self.model is None:
            raise ValueError("Modele non entraine")

        tree      = self.model.tree_
        n_samples = len(X)
        patterns  = []

        classes_ = list(self.model.classes_)
        try:
            class_1_idx = classes_.index(1)
        except ValueError:
            print("  Aucune classe positive dans le dataset")
            return []

        print(f"  Index classe CIBLE dans l arbre : {class_1_idx}")
        print(f"  Total feuilles a analyser : {tree.node_count}")

        feuilles_analysees = 0
        feuilles_rejetees  = 0

        def traverse(node_id: int, path: list):
            nonlocal feuilles_analysees, feuilles_rejetees

            is_leaf = (tree.children_left[node_id] == -1)

            if is_leaf:
                feuilles_analysees += 1
                # IMPORTANT : tree.value contient des poids (a cause de
                # class_weight=balanced), pas les comptages bruts.
                # On utilise n_node_samples pour le vrai total, et on
                # estime la repartition via les poids.
                values      = tree.value[node_id][0]
                weights_sum = sum(values)
                if weights_sum == 0:
                    return

                n_total     = int(tree.n_node_samples[node_id])
                prop_target = values[class_1_idx] / weights_sum
                n_target    = int(round(prop_target * n_total))
                confidence  = float(prop_target)
                support     = int(n_target)
                coverage    = float(n_total / n_samples)

                print(f"    Feuille #{node_id} : "
                      f"total={n_total} cible={n_target} "
                      f"conf={confidence:.0%} support={support}")

                if confidence >= min_confidence and support >= min_support:
                    pattern = self._build_pattern(
                        path, confidence, support, coverage
                    )
                    if pattern:
                        patterns.append(pattern)
                else:
                    feuilles_rejetees += 1
            else:
                feature   = self.feature_names[tree.feature[node_id]]
                threshold = tree.threshold[node_id]

                traverse(
                    tree.children_left[node_id],
                    path + [(feature, "<=", threshold)]
                )
                traverse(
                    tree.children_right[node_id],
                    path + [(feature, ">", threshold)]
                )

        traverse(0, [])

        print(f"  Feuilles analysees : {feuilles_analysees}")
        print(f"  Feuilles rejetees  : {feuilles_rejetees}")
        print(f"  {len(patterns)} patterns extraits (apres filtre)")

        patterns.sort(key=lambda p: p.confidence, reverse=True)
        return patterns

    def _build_pattern(
        self, path: list, confidence: float,
        support: int, coverage: float,
    ) -> Optional[ExtractedPattern]:
        """Construit un pattern depuis un chemin dans l'arbre."""
        if not path:
            return None

        description_parts = []
        json_logic_parts  = []
        conditions        = []

        for feature, op, threshold in path:
            threshold_rounded = round(float(threshold), 3)
            is_bool = threshold_rounded == 0.5

            if is_bool:
                if op == ">":
                    desc = self._feature_to_french(feature, True)
                    jl   = {"==": [{"var": feature}, 1]}
                else:
                    desc = self._feature_to_french(feature, False)
                    jl   = {"==": [{"var": feature}, 0]}
            else:
                desc = (
                    f"{feature.replace('_', ' ')} "
                    f"{'>' if op == '>' else '<='} "
                    f"{threshold_rounded}"
                )
                jl = {
                    ">" if op == ">" else "<=": [
                        {"var": feature}, threshold_rounded
                    ]
                }

            description_parts.append(desc)
            json_logic_parts.append(jl)
            conditions.append(f"{feature} {op} {threshold_rounded}")

        if len(json_logic_parts) == 1:
            json_logic = json_logic_parts[0]
        else:
            json_logic = {"and": json_logic_parts}

        return ExtractedPattern(
            condition   = json_logic,
            description = " ET ".join(description_parts),
            support     = support,
            confidence  = confidence,
            coverage    = coverage,
            tree_path   = " -> ".join(conditions),
        )

    @staticmethod
    def _feature_to_french(feature: str, value: bool) -> str:
        translations = {
            "is_fonctionnaire":      ("Est fonctionnaire",        "N est pas fonctionnaire"),
            "is_cdi":                ("Est en CDI",               "N est pas en CDI"),
            "is_retraite":           ("Est retraite",             "N est pas retraite"),
            "is_owner":              ("Est proprietaire",         "N est pas proprietaire"),
            "has_coborrower":        ("A un co-emprunteur",       "Pas de co-emprunteur"),
            "recidivous":            ("Est recidiviste",          "N est pas recidiviste"),
            "divorcing":             ("En cours de divorce",      "Pas de divorce en cours"),
            "rdc_undeclared_credit_payments": (
                "Credit cache dans RDC",
                "Pas de credit cache"
            ),
            "rdc_gambling_detected": ("Jeux detectes dans RDC",  "Pas de jeux detectes"),
            "banking_suspension":    ("Suspension bancaire",      "Pas de suspension"),
            "has_special_case":      ("Cas particulier",          "Pas de cas particulier"),
            "is_cdi_senior":         ("CDI senior (>= 24 mois)", "Pas CDI senior"),
        }

        if feature in translations:
            return translations[feature][0 if value else 1]

        feat_clean = feature.replace("_", " ")
        return f"{feat_clean} = {'Oui' if value else 'Non'}"

    def get_tree_text(self) -> str:
        if self.model is None:
            return "Modele non entraine"
        return export_text(
            self.model,
            feature_names=self.feature_names,
            max_depth=self.max_depth,
        )