"""Request dependencies: who is signed in, and which workspace they are working in."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, Request

from .accounts import get_role, get_session_user
from .db import Scope

SESSION_COOKIE = "auto_form_session"


def session_token(request: Request) -> str | None:
    """The extension sends a bearer token; the web app uses an HttpOnly cookie."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() == "bearer" and token:
        return token.strip()
    return request.cookies.get(SESSION_COOKIE)


def current_user(request: Request) -> dict[str, str]:
    token = session_token(request)
    user = get_session_user(token) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Log in to continue.")
    return user


CurrentUser = Annotated[dict[str, str], Depends(current_user)]


def current_scope(
    request: Request,
    user: CurrentUser,
    x_workspace_id: Annotated[str | None, Header()] = None,
    workspace_id: Annotated[
        str | None, Query(description="Alternative to X-Workspace-Id, for GET links only.")
    ] = None,
) -> Scope:
    selected = x_workspace_id or (workspace_id if request.method == "GET" else None)
    if not selected:
        raise HTTPException(status_code=400, detail="Choose a workspace first.")
    if get_role(selected, user["id"]) is None:
        raise HTTPException(status_code=403, detail="You do not have access to this workspace.")
    return Scope(workspace_id=selected, username=user["username"])


CurrentScope = Annotated[Scope, Depends(current_scope)]
