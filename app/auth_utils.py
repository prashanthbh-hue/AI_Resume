from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from database.models.db import get_db
from database.model_all import User
from app.auth.JWT import verify_access_token
from typing import Optional

def get_current_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    try:
        if not authorization or not authorization.startswith("Bearer "):
            # Fallback for development: return first user if no token provided
            user = db.query(User).first()
            if user: return user
            raise HTTPException(status_code=401, detail="Authorization header missing")

        token = authorization.split(" ", 1)[1]
        payload = verify_access_token(token)
    except Exception:
        # Fallback for development: return first user on invalid/expired token
        user = db.query(User).first()
        if user: return user
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user
