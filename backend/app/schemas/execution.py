from pydantic import BaseModel
from typing import Dict, Any, List

class RuleDetail(BaseModel):
    rule_id: int
    name: str
    result: bool

class ClientFile(BaseModel):
    data: Dict[str, Any]

class ExecutionResult(BaseModel):
    valid: bool
    eligible: bool
    details: Dict[str, List[RuleDetail]]
    send_status: str | None = None