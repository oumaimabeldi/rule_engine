from typing import List
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories.rule_repository import RuleRepository
from app.models.rule import Rule

class RuleService:
    def __init__(self, db: Session):
        self.repo = RuleRepository(db)

    def create_rule(self, rule_data: dict, current_user_id: int) -> Rule:
        rule = Rule(**rule_data, created_by_id=current_user_id)
        return self.repo.create(rule)

    def get_rule(self, rule_id: int) -> Rule:
        rule = self.repo.get_by_id(rule_id)
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        return rule

    def get_rules(self, limit: int = 100, offset: int = 0) -> List[Rule]:
        return self.repo.get_all(limit, offset)

    def update_rule(self, rule_id: int, updates: dict) -> Rule:
        rule = self.repo.update(rule_id, updates)
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        return rule

    def delete_rule(self, rule_id: int) -> bool:
        return self.repo.delete(rule_id)