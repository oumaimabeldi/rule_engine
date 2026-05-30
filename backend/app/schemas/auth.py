from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional


class Token(BaseModel):

    access_token: str
    token_type: str = Field(default="bearer", description="Type d'authentification")


class TokenRefresh(BaseModel):

    refresh_token: str


class UserLogin(BaseModel):

    email: EmailStr = Field(..., description="Adresse email de l'utilisateur")
    password: str = Field(..., min_length=8, description="Mot de passe")


class ClientCredentialsRequest(BaseModel):
    client_id: str = Field(..., min_length=3, max_length=120)
    client_secret: str = Field(..., min_length=8)


class ServiceTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    scope: str


class UserOut(BaseModel):

    id: int
    email: EmailStr
    name: Optional[str] = None
    role: str
    is_active: bool = True

    model_config = ConfigDict(from_attributes=True)