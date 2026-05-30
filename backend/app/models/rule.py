from typing import Optional
from typing import TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, JSON, Enum as SQLEnum, Integer, String, DateTime
import enum

from .base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


class RuleCategory(str, enum.Enum):
    VALIDATION = "VALIDATION"
    ELIGIBILITY = "ELIGIBILITY"
    CALCULATION = "CALCULATION"
    ANOMALY = "ANOMALY"
    SCORING = "SCORING"


class RuleStatus(str, enum.Enum):
    ACTIVE = "Active"
    INACTIVE = "Inactive"
    DRAFT = "Draft"
    ARCHIVED = "Archived"


class Rule(BaseModel):
    __tablename__ = "rules"

    code: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True, index=True)  # ← NOUVEAU
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    condition: Mapped[dict] = mapped_column(JSON, nullable=False)
    action: Mapped[dict] = mapped_column(JSON, nullable=False)
    category: Mapped[RuleCategory] = mapped_column(SQLEnum(RuleCategory), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[RuleStatus] = mapped_column(SQLEnum(RuleStatus), default=RuleStatus.DRAFT)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    # les relations
    created_by: Mapped["User"] = relationship("User", back_populates="created_rules")

    # je vais les ajouter après
    # suggestions: Mapped[list["SuggestionIA"]] = relationship("SuggestionIA", back_populates="regle")
    # executions: Mapped[list["ExecutionRegle"]] = relationship("ExecutionRegle", back_populates="regle")