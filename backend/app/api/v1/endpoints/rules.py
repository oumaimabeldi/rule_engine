from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_admin_user, get_current_user
from app.schemas.rule import RuleCreate, RuleOut, RuleUpdate
from app.services.rule_service import RuleService
from app.models.user import User

router = APIRouter(tags=["rules"])

@router.post("/rules", response_model=RuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(
    rule_data: RuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    service = RuleService(db)
    return service.create_rule(rule_data.model_dump(), current_user.id)

@router.get("/rules", response_model=List[RuleOut])
def get_rules(
    limit: int = 100, offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = RuleService(db)
    return service.get_rules(limit, offset)

@router.get("/rules/{rule_id}", response_model=RuleOut)
def get_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = RuleService(db)
    return service.get_rule(rule_id)

@router.put("/rules/{rule_id}", response_model=RuleOut)
def update_rule(
    rule_id: int,
    updates: RuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    service = RuleService(db)
    return service.update_rule(rule_id, updates.model_dump(exclude_unset=True))

@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    service = RuleService(db)
    deleted = service.delete_rule(rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Rule not found")
    return None