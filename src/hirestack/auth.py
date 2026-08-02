from __future__ import annotations
from datetime import UTC, datetime, timedelta
from uuid import UUID
from fastapi import Depends, Header, HTTPException
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session
from hirestack.config import get_settings
from hirestack.db import get_db
from hirestack.models import User

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALG = "HS256"

def hash_password(p: str) -> str:
    return pwd.hash(p)

def verify_password(p: str, h: str) -> bool:
    return pwd.verify(p, h)

def create_token(user_id: str) -> str:
    s = get_settings()
    exp = datetime.now(UTC) + timedelta(minutes=s.access_token_minutes)
    return jwt.encode({"sub": user_id, "exp": exp}, s.secret_key, algorithm=ALG)

def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Not authenticated")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALG])
        user = db.get(User, UUID(payload["sub"]))
    except (JWTError, KeyError, ValueError) as exc:
        raise HTTPException(401, "Invalid token") from exc
    if user is None:
        raise HTTPException(401, "Invalid token")
    return user
