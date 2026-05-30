from sqlalchemy.orm import Session
from app.repositories.rule_repository import RuleRepository
from app.models.rule import RuleStatus


class RuleLoader:
    def __init__(self, db: Session):
        self.rule_repo = RuleRepository(db)

    def load_active_rules(self, category: str = None):
        rules = self.rule_repo.get_active_rules(category=category)
        rules.sort(key=lambda r: r.priority)  
        return rules