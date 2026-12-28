from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.player import Player

oauth2_scheme = HTTPBearer(auto_error=False)


def _bearer_error(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Player:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _bearer_error("Token diperlukan")

    payload = decode_token(credentials.credentials)
    if payload is None:
        raise _bearer_error("Token tidak valid atau kadaluarsa")

    username = payload.get("sub")
    if not isinstance(username, str) or not username:
        raise _bearer_error("Token tidak valid")

    player = db.query(Player).filter(Player.username == username).first()
    if player is None:
        raise _bearer_error("Pengguna tidak ditemukan")
    if not player.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Akun tidak aktif")
    return player
