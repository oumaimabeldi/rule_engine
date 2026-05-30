from fastapi import APIRouter

from app.api.v1.endpoints import execution
from app.api.v1.endpoints import ai_scoring
from app.api.v1.endpoints import ai_evaluation        # ← AJOUT
from app.api.v1.endpoints import rule_learning
from app.api.v1.endpoints import advisor_feedbacks
from app.api.v1.endpoints import model_versions
from app.api.v1.endpoints import mlops
from app.api.v1.endpoints import dashboard
from .endpoints import client_files
from .endpoints import auth
from .endpoints import rules

api_router = APIRouter(prefix="/api/v1", tags=["api-v1"])


api_router.include_router(auth.router)
api_router.include_router(rules.router)
api_router.include_router(execution.router)
api_router.include_router(ai_scoring.router)
api_router.include_router(ai_evaluation.router)          # ← AJOUT
api_router.include_router(rule_learning.router)
api_router.include_router(advisor_feedbacks.router)
api_router.include_router(model_versions.router)
api_router.include_router(mlops.router)
api_router.include_router(dashboard.router)
api_router.include_router(client_files.router, prefix="")