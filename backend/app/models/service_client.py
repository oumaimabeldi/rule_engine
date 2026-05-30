from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Boolean

from app.models.base import BaseModel


class ServiceClient(BaseModel):
    __tablename__ = "service_clients"

    client_id: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    client_secret_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    scopes: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)