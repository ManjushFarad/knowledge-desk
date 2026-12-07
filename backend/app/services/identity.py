from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Workspace
from app.db.session import get_session

COOKIE_NAME = "knowledge_workspace"

async def get_workspace(request: Request, session: AsyncSession = Depends(get_session)) -> Workspace:
    try:
        workspace_id = UUID(request.cookies.get(COOKIE_NAME, ""))
    except ValueError as error:
        raise HTTPException(status_code=401, detail="Workspace session is missing") from error
    workspace = await session.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=401, detail="Workspace session is expired")
    return workspace
