from fastapi import APIRouter, Depends, Request, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.deps import get_db # noqa
from app.core.artifact import build_artifact # noqa
from app.core.auth import AdminLoginRequest, Token, create_access_token, get_current_admin # noqa
from app.core.settings import settings # noqa

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/login", response_model=Token)
async def admin_login(body: AdminLoginRequest):
    if (
        body.username != settings.admin_username
        or body.password != settings.admin_password
    ):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    token = create_access_token({"sub": body.username, "is_admin": True})
    return Token(access_token=token)


@router.post("/refresh")
async def refresh(request: Request, db: Session = Depends(get_db), current_admin: str = Depends(get_current_admin)):
    """
    Rebuild the in-memory recommendation artifact and atomically swap it in.
    """
    new_art = build_artifact(db)
    with request.app.state.artifact_lock:
        request.app.state.artifact = new_art

    request.app.state.artifact_version += 1

    df = new_art.df
    ratings_total = int(len(df)) if df is not None else 0
    books_total = int(df["book_id"].nunique()) if df is not None and not df.empty else 0

    return {
        "ok": True,
        "books": books_total,
        "ratings": ratings_total,
    }

class MinCommonResponse(BaseModel):
    min_common_ratings: int

class MinCommonUpdate(BaseModel):
    value: int

@router.get("/settings/min-common", response_model=MinCommonResponse)
def get_min_common(request: Request, current_admin: str = Depends(get_current_admin)):
    return MinCommonResponse(
        min_common_ratings=request.app.state.min_ratings
    )

@router.post("/settings/min-common", response_model=MinCommonResponse)
def set_min_common(request: Request, body: MinCommonUpdate, current_admin: str = Depends(get_current_admin)):
    v = min(max(0, int(body.value)), 50)
    request.app.state.min_ratings = v
    return MinCommonResponse(min_common_ratings=v)

