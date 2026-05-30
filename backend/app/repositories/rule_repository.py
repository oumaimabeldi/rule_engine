from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete

from app.models.rule import Rule, RuleCategory, RuleStatus

class RuleRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, rule: Rule) -> Rule:
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def get_by_id(self, rule_id: int) -> Optional[Rule]:
        stmt = select(Rule).where(Rule.id == rule_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_all(self, limit: int = 100, offset: int = 0) -> List[Rule]:
        stmt = select(Rule).offset(offset).limit(limit)
        return self.db.execute(stmt).scalars().all()



    def update(self, rule_id: int, updates: dict) -> Optional[Rule]:
        stmt = update(Rule).where(Rule.id == rule_id).values(**updates)
        self.db.execute(stmt)
        self.db.commit()
        return self.get_by_id(rule_id)

    def delete(self, rule_id: int) -> bool:
        stmt = delete(Rule).where(Rule.id == rule_id)
        result = self.db.execute(stmt)
        self.db.commit()
        return result.rowcount > 0
    def get_active_rules(self, category: Optional[str] = None) -> List[Rule]:
        stmt = select(Rule).where(Rule.status == RuleStatus.ACTIVE)

        if category:
            try:
                rule_category = RuleCategory(category)
            except ValueError:
                return []
            stmt = stmt.where(Rule.category == rule_category)

        stmt = stmt.order_by(Rule.priority.asc())
        return self.db.execute(stmt).scalars().all()