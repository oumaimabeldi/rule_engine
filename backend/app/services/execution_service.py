from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import time
import httpx
from fastapi import HTTPException

from app.services.rule_loader import RuleLoader
from app.utils.json_logic import execute_rule
from app.models.execution_log import ExecutionLog
from app.core.config import settings


class ExecutionService:
    def __init__(self, db: Session):
        self.db = db
        self.rule_loader = RuleLoader(db)

    def execute_and_send(self, file_data: Dict[str, Any], user_id: Optional[int] = None) -> Dict:
        start = time.time()

        validation_rules = self.rule_loader.load_active_rules("Validation")
        eligibility_rules = self.rule_loader.load_active_rules("Eligibility")

        valid = True
        eligible = True
        details = {"validation": [], "eligibility": []}

        for rule in validation_rules:
            try:
                res = execute_rule(rule.condition, file_data)
            except ValueError as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid validation rule {rule.id}: {exc}",
                )
            details["validation"].append({"rule_id": rule.id, "name": rule.name, "result": res})
            if not res:
                valid = False

        for rule in eligibility_rules:
            try:
                res = execute_rule(rule.condition, file_data)
            except ValueError as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid eligibility rule {rule.id}: {exc}",
                )
            details["eligibility"].append({"rule_id": rule.id, "name": rule.name, "result": res})
            if not res:
                eligible = False

        result = {
            "valid": valid,
            "eligible": eligible,
            "details": details
        }

        execution_time_ms = int((time.time() - start) * 1000)
        used_rule_ids = [r.id for r in validation_rules + eligibility_rules]

      
        log = ExecutionLog(
            execution_time_ms=execution_time_ms,
            used_rule_ids=used_rule_ids,
            status="SUCCESS" if valid and eligible else "PARTIAL",
            user_id=user_id,
            summary=f"Valid: {valid} | Eligible: {eligible}"
        )
        self.db.add(log)
        self.db.commit()

        # for immediate sending
        if valid and eligible:
            if not settings.OTHER_PLATFORM_URL:
                result["send_status"] = "SKIPPED"
                return result

            try:
                headers = {}
                if settings.OTHER_PLATFORM_KEY:
                    headers["Authorization"] = f"Bearer {settings.OTHER_PLATFORM_KEY}"

                with httpx.Client(timeout=10) as client:
                    resp = client.post(settings.OTHER_PLATFORM_URL, json=file_data, headers=headers)
                    result["send_status"] = "SUCCESS" if resp.status_code == 200 else "FAILED"
            except Exception as e:
                result["send_status"] = "FAILED"

        return result