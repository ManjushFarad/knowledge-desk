from __future__ import annotations

import hashlib
import hmac
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import User, Workspace, WorkspaceCollection
from app.db.session import get_session
from app.schemas.api import AccountCredentials
from app.services.identity import COOKIE_NAME, get_workspace

router = APIRouter(prefix="/auth", tags=["Authentication"])
COOKIE_AGE = 60 * 60 * 24 * 30


def _set_workspace_cookie(response: Response, workspace_id: UUID) -> None:
    response.set_cookie(
        COOKIE_NAME,
        str(workspace_id),
        max_age=COOKIE_AGE,
        httponly=True,
        secure=get_settings().COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def _password_matches(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split(":", 1)
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, MemoryError):
        return False


async def _new_guest_workspace(session: AsyncSession) -> Workspace:
    workspace = Workspace()
    session.add(workspace)
    await session.flush()
    session.add(WorkspaceCollection(workspace_id=workspace.id, name=get_settings().QDRANT_COLLECTION))
    await session.commit()
    return workspace


@router.get("/session")
async def get_session_status(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    workspace = None
    try:
        workspace_id = UUID(request.cookies.get(COOKIE_NAME, ""))
        workspace = await session.get(Workspace, workspace_id)
    except ValueError:
        pass
    if workspace is None:
        workspace = await _new_guest_workspace(session)
        _set_workspace_cookie(response, workspace.id)
    user = await session.get(User, workspace.user_id) if workspace.user_id else None
    return {"authenticated": user is not None, "username": user.username if user else None}


@router.post("/register", status_code=201)
async def register(
    credentials: AccountCredentials,
    response: Response,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> dict:
    if workspace.user_id:
        raise HTTPException(status_code=409, detail="This workspace already has an account")
    username = credentials.username.strip().lower()
    existing = await session.scalar(select(User).where(User.username == username))
    if existing:
        raise HTTPException(status_code=409, detail="That username is already in use")
    user = User(username=username, password_hash=_hash_password(credentials.password))
    session.add(user)
    await session.flush()
    workspace.user_id = user.id
    await session.commit()
    _set_workspace_cookie(response, workspace.id)
    return {"authenticated": True, "username": user.username}


@router.post("/login")
async def login(
    credentials: AccountCredentials,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    username = credentials.username.strip().lower()
    user = await session.scalar(select(User).where(User.username == username))
    if not user or not _password_matches(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Username or password is incorrect")
    workspace = await session.scalar(select(Workspace).where(Workspace.user_id == user.id))
    if workspace is None:
        raise HTTPException(status_code=500, detail="The account workspace is missing")
    _set_workspace_cookie(response, workspace.id)
    return {"authenticated": True, "username": user.username}


@router.post("/logout")
async def logout(
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    workspace = await _new_guest_workspace(session)
    _set_workspace_cookie(response, workspace.id)
    return {"authenticated": False, "username": None}
