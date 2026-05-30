"""
MLflow Tracker Service
=======================
Wrapper autour de MLflow pour logger les entrainements ML.

Pattern d'utilisation :
    tracker = MLflowTracker(experiment_name="xgboost-scoring")

    with tracker.start_run(run_name="retrain_v1.3") as run_id:
        tracker.log_params({"n_estimators": 300, "max_depth": 6})
        # ... entrainement ...
        tracker.log_metrics({"accuracy": 0.99, "f1": 0.98})
        tracker.log_artifact("/path/to/model.pkl")

    print(f"Run ID : {run_id}")
"""
import os
from typing import Dict, Any, Optional
from contextlib import contextmanager

import mlflow
from mlflow.tracking import MlflowClient


# ============================================================
# CONFIGURATION
# ============================================================
MLFLOW_TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    "http://mlflow:5000",   # nom du service Docker
)

DEFAULT_EXPERIMENT = "BourseCredit-IA"


class MLflowTracker:
    """Wrapper autour de MLflow pour simplifier le tracking."""

    def __init__(self, experiment_name: str = DEFAULT_EXPERIMENT):
        self.experiment_name = experiment_name
        self.client          = None
        self.ready           = False

        try:
            mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
            mlflow.set_experiment(experiment_name)
            self.client = MlflowClient(tracking_uri=MLFLOW_TRACKING_URI)
            self.ready  = True
            print(f"  MLflow OK : {MLFLOW_TRACKING_URI} | "
                  f"experiment={experiment_name}")
        except Exception as e:
            print(f"  MLflow indisponible : {e}")
            self.ready = False

    # ========================================================
    # CONTEXT MANAGER POUR UN RUN
    # ========================================================
    @contextmanager
    def start_run(
        self,
        run_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
    ):
        if not self.ready:
            yield None
            return

        try:
            # IMPORTANT : forcer l'experiment AVANT chaque run
            # car set_experiment est global et peut etre ecrase
            # par un autre service MLflowTracker dans le meme process.
            experiment = mlflow.get_experiment_by_name(self.experiment_name)
            experiment_id = experiment.experiment_id if experiment else None

            with mlflow.start_run(
                run_name=run_name,
                experiment_id=experiment_id,
            ) as run:
                if tags:
                    for k, v in tags.items():
                        mlflow.set_tag(k, str(v))
                yield run.info.run_id
        except Exception as e:
            print(f"  Erreur MLflow start_run : {e}")
            yield None

    # ========================================================
    # LOGGING
    # ========================================================
    def log_params(self, params: Dict[str, Any]):
        """Log des hyperparametres."""
        if not self.ready:
            return
        try:
            # MLflow accepte uniquement strings, ints, floats, bools
            clean = {
                k: str(v) if not isinstance(v, (int, float, bool, str)) else v
                for k, v in params.items()
            }
            mlflow.log_params(clean)
        except Exception as e:
            print(f"  Erreur log_params : {e}")

    def log_metrics(
        self,
        metrics: Dict[str, float],
        step: Optional[int] = None,
    ):
        """Log des metriques (accuracy, F1, loss...)"""
        if not self.ready:
            return
        try:
            clean = {
                k: float(v) for k, v in metrics.items()
                if isinstance(v, (int, float))
            }
            if step is not None:
                mlflow.log_metrics(clean, step=step)
            else:
                mlflow.log_metrics(clean)
        except Exception as e:
            print(f"  Erreur log_metrics : {e}")

    def log_artifact(self, path: str, artifact_path: Optional[str] = None):
        """Log un fichier (modele.pkl, plot.png...) dans MLflow."""
        if not self.ready:
            return
        try:
            mlflow.log_artifact(path, artifact_path=artifact_path)
        except Exception as e:
            print(f"  Erreur log_artifact : {e}")

    def log_dict(self, data: Dict, filename: str):
        """Log un dict en JSON dans MLflow."""
        if not self.ready:
            return
        try:
            mlflow.log_dict(data, filename)
        except Exception as e:
            print(f"  Erreur log_dict : {e}")

    # ========================================================
    # REGISTRY
    # ========================================================
    def register_model(
        self,
        run_id: str,
        artifact_path: str,
        model_name: str,
    ) -> Optional[str]:
        """
        Enregistre un modele dans le Model Registry MLflow.
        Retourne la version (string) ou None si echec.
        """
        if not self.ready:
            return None
        try:
            uri = f"runs:/{run_id}/{artifact_path}"
            result = mlflow.register_model(uri, model_name)
            return str(result.version)
        except Exception as e:
            print(f"  Erreur register_model : {e}")
            return None

    # ========================================================
    # LECTURE
    # ========================================================
    def get_run_url(self, run_id: str) -> str:
        """URL publique du run pour l'UI MLflow."""
        # Adapte si tu utilises un autre host
        base_url = os.getenv("MLFLOW_PUBLIC_URL", "http://localhost:5000")
        return f"{base_url}/#/experiments/0/runs/{run_id}"