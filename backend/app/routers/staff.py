from typing import Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from app.auth import end_staff_session, staff_login
from app.db import get_db

router = APIRouter(prefix="/api/staff")


class Login(BaseModel):
    role: Literal["desk", "admin", "stand"]
    secret: str
    # The device key this phone got at its last login: it skips the line a flood of wrong passwords fills
    device: str = Field(default="", max_length=64)


class Token(BaseModel):
    token: str
    # Kept on the phone for its next logins
    device: str


@router.post("/login")
async def login(body: Login, request: Request) -> Token:
    # The PIN or password alone says which account it is; with no account of the role the screen stays locked
    _, token, device = await staff_login(request, body.role, body.secret, body.device)
    return Token(token=token, device=device)


@router.post("/logout")
def logout(authorization: str | None = Header(default=None), db: DbSession = Depends(get_db)) -> dict:
    # «Выйти» on any staff or admin page: this device's session stops working. Repeating it is still OK.
    end_staff_session(db, authorization)
    return {"ok": True}
