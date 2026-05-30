
from datetime import datetime, timedelta, timezone
from typing import Optional, Set

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status

from app.core.config import settings

# ====================== BLACKLIST (pour logout) ======================
# En développement : stockage en mémoire
# En production : à remplacer par Redis ou une table en base
blacklisted_tokens: Set[str] = set()


def blacklist_token(token: str) -> None:
    """Ajoute un token à la blacklist (logout)"""
    blacklisted_tokens.add(token)


def is_token_blacklisted(token: str) -> bool:
    """Vérifie si un token a été révoqué"""
    return token in blacklisted_tokens


# ====================== HASHAGE DES MOTS DE PASSE ======================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie si le mot de passe en clair correspond au hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Retourne le hash bcrypt d'un mot de passe"""
    return pwd_context.hash(password)


# ====================== CRÉATION DES TOKENS JWT ======================
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crée un access token JWT"""
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    
    to_encode.update({
        "exp": expire,
        "type": "access"
    })

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict) -> str:
    """Crée un refresh token JWT"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({
        "exp": expire,
        "type": "refresh"
    })

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# ====================== DÉCODAGE ET VALIDATION ======================
def decode_token(token: str) -> dict:
    """
    Décode un token JWT et vérifie s'il est valide et non révoqué
    """
    if is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token révoqué (déconnexion effectuée)",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré",
            headers={"WWW-Authenticate": "Bearer"},
        )