from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.service_client import ServiceClient


class ServiceClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_client_id(self, client_id: str) -> Optional[ServiceClient]:
        stmt = select(ServiceClient).where(ServiceClient.client_id == client_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def create(self, client: ServiceClient) -> ServiceClient:
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client