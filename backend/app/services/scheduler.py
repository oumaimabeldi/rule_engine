"""
Scheduler MLOps
===============
Cron automatique pour declencher le pipeline MLOps.

Jobs configures :
  - mlops_weekly  : tous les Lundis a 03h00
  - mlops_daily   : tous les jours a 04h00 (optionnel, desactive par defaut)

Le scheduler demarre automatiquement au lancement du backend.
"""
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from app.core.database import SessionLocal
from app.ai.mlops_orchestrator import MLOpsOrchestrator


logger = logging.getLogger(__name__)


class MLOpsScheduler:
    """Scheduler pour MLOps automatique."""

    def __init__(self):
        self.scheduler = BackgroundScheduler(
            timezone="Europe/Paris",
            job_defaults={
                "coalesce":      True,
                "max_instances": 1,
                "misfire_grace_time": 3600,
            },
        )
        self._setup_listeners()

    def _setup_listeners(self):
        """Logs des executions de jobs."""
        def job_executed(event):
            logger.info(f"  Job {event.job_id} executed at {event.scheduled_run_time}")
        def job_error(event):
            logger.error(f"  Job {event.job_id} FAILED : {event.exception}")
        self.scheduler.add_listener(job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(job_error, EVENT_JOB_ERROR)

    def setup_jobs(self):
        """Configure les jobs cron."""
        self.scheduler.add_job(
            func=self._run_mlops_job,
            trigger=CronTrigger(
                day_of_week="mon",
                hour=3,
                minute=0,
                timezone="Europe/Paris",
            ),
            id="mlops_weekly",
            name="MLOps weekly retrain (Lundi 03h00)",
            replace_existing=True,
        )

        # Job 2 (optionnel) : MLOps quotidien a 04h00
        # self.scheduler.add_job(
        #     func=self._run_mlops_job,
        #     trigger=CronTrigger(hour=4, minute=0),
        #     id="mlops_daily",
        #     name="MLOps daily retrain (04h00)",
        # )

        print("  Scheduler configure :")
        for job in self.scheduler.get_jobs():
            # ✅ FIX : next_run_time n'existe pas encore avant start()
            print(f"    - {job.name} -> trigger : {job.trigger}")

    def start(self):
        """Demarre le scheduler."""
        if self.scheduler.running:
            return
        try:
            self.setup_jobs()
            self.scheduler.start()
            print("  Scheduler MLOps demarre")
        except Exception as e:
            print(f"  Erreur scheduler : {e}")

    def shutdown(self):
        """Arrete le scheduler proprement."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            print("  Scheduler MLOps arrete")

    def _run_mlops_job(self):
        """Execute le pipeline MLOps complet."""
        print("\n" + "=" * 70)
        print(f"  [CRON] MLOps automatique declenche a {datetime.utcnow()}")
        print("=" * 70)

        db = SessionLocal()
        try:
            orchestrator = MLOpsOrchestrator(db)
            result = orchestrator.run_full_mlops(
                triggered_by_user_id = None,
                description          = "MLOps automatique (cron Lundi 03h00)",
                run_xgboost          = True,
                run_rule_learning    = True,
            )
            print(f"  [CRON] MLOps termine : {result['overall_status']}")
            return result
        except Exception as e:
            print(f"  [CRON] Erreur : {e}")
            return {"status": "error", "error": str(e)}
        finally:
            db.close()

    def get_jobs_info(self) -> list:
        """Retourne info sur les jobs (pour API)."""
        jobs_info = []
        for job in self.scheduler.get_jobs():
            # ✅ FIX : getattr evite l'AttributeError si next_run_time absent
            next_run = getattr(job, "next_run_time", None)
            jobs_info.append({
                "id":            job.id,
                "name":          job.name,
                "next_run_time": next_run.isoformat() if next_run else None,
                "trigger":       str(job.trigger),
            })
        return jobs_info


# Instance globale
mlops_scheduler = MLOpsScheduler()