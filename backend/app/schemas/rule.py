from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, Any, Union, Dict
from datetime import datetime

from app.models.rule import RuleCategory, RuleStatus


class RuleBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=255, description="Rule name")
    description: Optional[str] = Field(None, max_length=1024, description="Rule description")

    # condition : peut être un Dict JSON Logic ({"==": [...]})
    # OU un bool (True/False pour les règles "always apply" type CALCULATION).
    condition: Union[Dict[str, Any], bool] = Field(
        ...,
        description="JSON Logic condition (dict) or boolean (always/never apply)"
    )

    # action : toujours un dict ({"set": ...}, {"reject": ...}, {"flag_pending": ...})
    action: Dict[str, Any] = Field(..., description="Action to execute when condition is met")

    category: RuleCategory = Field(..., description="Rule category (Validation, Eligibility, Calculation, Scoring)")
    priority: int = Field(default=0, ge=0, description="Rule priority level")
    status: RuleStatus = Field(default=RuleStatus.DRAFT, description="Rule status (Active, Inactive, Draft, Archived)")


class RuleCreate(RuleBase):
    pass


class RuleUpdate(RuleBase):
    name: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=1024)
    condition: Optional[Union[Dict[str, Any], bool]] = Field(None)
    action: Optional[Dict[str, Any]] = Field(None)
    category: Optional[RuleCategory] = Field(None)
    priority: Optional[int] = Field(None, ge=0)
    status: Optional[RuleStatus] = Field(None)


class RuleOut(RuleBase):
    id: int
    version: int = 1
    created_by_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)