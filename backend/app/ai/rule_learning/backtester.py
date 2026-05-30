"""
Backtester
==========
Simule l'impact d'une règle candidate sur les dossiers existants.
"""
from typing import Dict
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session

from app.models.client_file import ClientFile, ClientFileSource
from app.ai.prepare_features import (
    encode_categorical, encode_booleans,
    handle_missing_values, create_derived_features,
    drop_unused_columns,
)


class Backtester:
    """
    Simule l'impact d'une règle candidate sur les dossiers BDD.
    """

    def __init__(self, db: Session):
        self.db = db
        self._df: pd.DataFrame | None = None

    def _load_data(self) -> pd.DataFrame:
        """Charge et prépare les dossiers une seule fois."""
        if self._df is not None:
            return self._df

        rows = self.db.query(ClientFile).filter(
            ClientFile.source == ClientFileSource.SYNTHETIC
        ).all()

        records = []
        labels  = []
        for r in rows:
            d = dict(r.data)
            label = r.label.value if hasattr(r.label, "value") else str(r.label)
            label = label.replace("ClientFileLabel.", "")
            labels.append(label)
            records.append(d)

        df = pd.DataFrame(records)

        # Pipeline CRISP-DM (supprime les colonnes texte)
        df = encode_categorical(df)
        df = encode_booleans(df)
        df = handle_missing_values(df)
        df = create_derived_features(df)
        df = drop_unused_columns(df)

        # IMPORTANT : ré-injecter current_label APRÈS le pipeline
        df["current_label"] = labels

        self._df = df
        print(f"  Backtest dataset : {len(df)} dossiers charges")
        return df

    def evaluate_condition(
        self,
        condition: dict,
        new_label: str = "PENDING",
    ) -> Dict:
        """
        Évalue une condition JSON Logic sur tous les dossiers.
        """
        df = self._load_data()

        # Appliquer la condition
        mask = self._apply_condition(df, condition)
        affected = df[mask]
        n_total    = len(df)
        n_affected = len(affected)

        if n_affected == 0:
            return {
                "n_total":      n_total,
                "n_affected":   0,
                "pct_affected": 0.0,
                "label_changes": {},
                "new_label":    new_label,
                "description":  "Aucun dossier affecte par cette regle.",
            }

        # Calculer les changements de labels
        label_changes: Dict[str, int] = {}
        for label in ["ACCEPTED", "PENDING", "REJECTED"]:
            count = (affected["current_label"] == label).sum()
            if count > 0:
                label_changes[label] = int(count)

        pct = n_affected / n_total * 100

        # Description lisible
        changes_desc = ", ".join([
            f"{count} {label}"
            for label, count in label_changes.items()
        ])
        description = (
            f"Cette regle affecterait {n_affected} dossiers "
            f"({pct:.1f}% du total) : {changes_desc}. "
            f"Ces dossiers passeraient au statut {new_label}."
        )

        return {
            "n_total":      n_total,
            "n_affected":   n_affected,
            "pct_affected": float(round(pct, 2)),
            "label_changes": label_changes,
            "new_label":    new_label,
            "description":  description,
        }

    def _apply_condition(
        self,
        df: pd.DataFrame,
        condition: dict,
    ) -> pd.Series:
        """
        Applique une condition JSON Logic simplifiée sur le DataFrame.
        Supporte : and, or, >, >=, <, <=, ==, !, var
        """
        try:
            return self._eval_node(df, condition)
        except Exception as e:
            print(f"  Erreur evaluation condition : {e}")
            return pd.Series([False] * len(df), index=df.index)

    def _eval_node(
        self,
        df: pd.DataFrame,
        node,
    ) -> pd.Series:
        """Évalue récursivement un nœud JSON Logic."""
        if not isinstance(node, dict):
            return pd.Series([bool(node)] * len(df), index=df.index)

        op = list(node.keys())[0]
        args = node[op]

        # Variable
        if op == "var":
            col = str(args)
            if col in df.columns:
                return df[col].astype(float) != 0
            return pd.Series([False] * len(df), index=df.index)

        # Opérateurs de comparaison
        if op in (">", ">=", "<", "<=", "=="):
            left  = self._get_value(df, args[0])
            right = self._get_scalar(args[1])
            ops = {
                ">":  lambda a, b: a > b,
                ">=": lambda a, b: a >= b,
                "<":  lambda a, b: a < b,
                "<=": lambda a, b: a <= b,
                "==": lambda a, b: a == b,
            }
            return ops[op](left, right)

        # Négation
        if op == "!":
            return ~self._eval_node(df, args)

        # ET logique
        if op == "and":
            result = pd.Series([True] * len(df), index=df.index)
            for arg in args:
                result = result & self._eval_node(df, arg)
            return result

        # OU logique
        if op == "or":
            result = pd.Series([False] * len(df), index=df.index)
            for arg in args:
                result = result | self._eval_node(df, arg)
            return result

        return pd.Series([False] * len(df), index=df.index)

    def _get_value(
        self, df: pd.DataFrame, node
    ) -> pd.Series:
        """Récupère une colonne ou une valeur scalaire."""
        if isinstance(node, dict) and "var" in node:
            col = node["var"]
            if col in df.columns:
                return df[col].astype(float)
            return pd.Series([0.0] * len(df), index=df.index)
        return pd.Series([float(node)] * len(df), index=df.index)

    def _get_scalar(self, node) -> float:
        """Extrait une valeur scalaire."""
        if isinstance(node, dict) and "var" in node:
            return 0.0
        return float(node)