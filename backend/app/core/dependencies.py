
from typing import Annotated, Any

from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_token
from app.core.database import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.service_client_repository import ServiceClientRepository


# Schéma pour extraire automatiquement le token Bearer des routes protégées
bearer_scheme = HTTPBearer(
    scheme_name="JWT",
    description="Utilisez le token JWT obtenu après connexion"
)


# Dépendance pour récupérer le token brut (utilisé uniquement pour le logout)
def get_raw_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None
) -> str:
    """
    Extrait le token JWT brut du header Authorization: Bearer xxx
    Utilisé uniquement pour le logout
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header manquant",
            headers={"WWW-Authenticate": "Bearer"},
        )

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Format invalide. Attendu : Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = parts[1]
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token vide",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token


# Dépendance principale : récupérer l'utilisateur connecté
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Décode le token JWT et retourne l'utilisateur connecté
    """
    token = credentials.credentials
    
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré",
            headers={"WWW-Authenticate": "Bearer"},
        )

    repo = UserRepository(db)
    user = repo.get_by_id(user_id)

    if not user:
        raise HTTPException(status_code=401, detail="Utilisateur non trouvé")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Compte désactivé")

    return user


# Dépendance pour les routes réservées aux admins
def get_current_admin_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès administrateur requis"
        )
    return current_user


def get_current_evaluate_principal(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    token = credentials.credentials

    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_use = payload.get("token_use")

    if token_use == "service_client":
        client_id = payload.get("client_id")
        if not client_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid service token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        client_repo = ServiceClientRepository(db)
        client = client_repo.get_by_client_id(client_id)
        if not client or not client.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Service client not found or inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )

        scopes_payload = payload.get("scopes", [])
        if isinstance(scopes_payload, str):
            scopes = [scope for scope in scopes_payload.split() if scope]
        else:
            scopes = list(scopes_payload)

        if "evaluate:run" not in scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Missing required scope: evaluate:run",
            )

        return {
            "principal_type": "service_client",
            "client_id": client.client_id,
            "user_id": None,
            "scopes": scopes,
        }

    user_id = payload.get("sub")
    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_repo = UserRepository(db)
    user = user_repo.get_by_id(user_id_int)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user",
        )

    return {
        "principal_type": "user",
        "user_id": user.id,
        "user": user,
    }