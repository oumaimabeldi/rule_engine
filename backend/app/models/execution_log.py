from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, Integer, String, JSON
from sqlalchemy.sql import func
import uuid

from .base import BaseModel


class ExecutionLog(BaseModel):
    __tablename__ = "execution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    execution_date: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    execution_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    
    used_rule_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="SUCCESS")
    user_id: Mapped[int] = mapped_column(Integer, nullable=True)
    summary: Mapped[str] = mapped_column(String(255), nullable=True)