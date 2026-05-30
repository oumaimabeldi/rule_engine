from datetime import timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
)
from app.repositories.user_repository import UserRepository
from app.models.user import User
from app.repositories.service_client_repository import ServiceClientRepository
from app.models.service_client import ServiceClient

class AuthService:

    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)
        self.service_client_repo = ServiceClientRepository(db)
    # cette méthode est pour authentifier l'utilisateur lors du login
    def authenticate (self, email: str, password: str) -> User:
        user = self.user_repo.get_by_email(email)  
        if not user :
            raise HTTPException (
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="email ou mot de passe incorrect",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not verify_password(password, user.hashed_password):
            raise HTTPException (
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="email ou mot de passe incorrect",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException (
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Utilisateur inactif",
            )
        return user
    # cette méthode est pour générer les tokens d'accès et de rafraîchissement après une authentification réussie
    def create_tokens(self, user: User) -> dict:
        access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        refresh_expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        access_token = create_access_token(
            data={
                "sub": str(user.id),
                "email": user.email,
                "role": user.role
            },
            expires_delta=access_expires
        )

        refresh_token = create_refresh_token(
            data={"sub": str(user.id)}
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }

    def authenticate_service_client(self, client_id: str, client_secret: str) -> ServiceClient:
        client = self.service_client_repo.get_by_client_id(client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid client credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not client.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Client is inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not verify_password(client_secret, client.client_secret_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid client credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return client

    def create_service_token(self, client: ServiceClient) -> dict:
        access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        scopes = [scope for scope in client.scopes.split() if scope]

        access_token = create_access_token(
            data={
                "sub": f"service_client:{client.client_id}",
                "client_id": client.client_id,
                "token_use": "service_client",
                "scopes": scopes,
            },
            expires_delta=access_expires,
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "scope": client.scopes,
        }