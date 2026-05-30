from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_evaluate_principal
from app.schemas.execution import ClientFile, ExecutionResult
from app.services.execution_service import ExecutionService

router = APIRouter(tags=["execution"])

@router.post("/evaluate", response_model=ExecutionResult)
def evaluate_file(
    file: ClientFile,
    db: Session = Depends(get_db),
    principal: dict = Depends(get_current_evaluate_principal),
):
    service = ExecutionService(db)
    return service.execute_and_send(file.data, principal.get("user_id"))