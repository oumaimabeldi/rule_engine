

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_current_admin_user, get_raw_token
from app.core.security import blacklist_token
from app.schemas.auth import Token, UserLogin, UserOut, ClientCredentialsRequest, ServiceTokenResponse
from app.services.auth_service import AuthService
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(
    credentials: UserLogin,         
    db: Session = Depends(get_db)
):
   
    auth_service = AuthService(db)
    user = auth_service.authenticate(credentials.email, credentials.password)
    tokens = auth_service.create_tokens(user)
    return tokens


@router.post("/token", response_model=ServiceTokenResponse)
def client_credentials_token(
    credentials: ClientCredentialsRequest,
    db: Session = Depends(get_db),
):
    auth_service = AuthService(db)
    client = auth_service.authenticate_service_client(credentials.client_id, credentials.client_secret)
    return auth_service.create_service_token(client)


@router.post("/logout")
def logout(
    raw_token: str = Depends(get_raw_token),
    current_user: User = Depends(get_current_user)
):
   
    blacklist_token(raw_token)
    return {"message": "Déconnexion réussie", "detail": "Token révoqué"}


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_admin_user)):
   
    return current_user