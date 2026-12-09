from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.api.dependencies import (
    CurrentSession,
    CurrentUser,
    DatabaseSession,
)
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    SessionResponse,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import auth_service
from app.services.session_service import session_service

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    request: RegisterRequest,
    db: DatabaseSession,
):
    return await auth_service.register(db, request)


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    request: LoginRequest,
    http_request: Request,
    response: Response,
    db: DatabaseSession,
):
    response.headers["Cache-Control"] = "no-store"

    return await auth_service.login(
        db=db,
        request=request,
        user_agent=http_request.headers.get("user-agent"),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
async def refresh(
    request: RefreshRequest,
    response: Response,
    db: DatabaseSession,
):
    response.headers["Cache-Control"] = "no-store"

    return await session_service.refresh(
        db=db,
        refresh_token=request.refresh_token.get_secret_value(),
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(
    db: DatabaseSession,
    current_user: CurrentUser,
    session: CurrentSession,
):
    await session_service.logout(
        db=db,
        session_id=session.id,
        user_id=current_user.id,
    )

    return Response(status_code=204)


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout_all(
    db: DatabaseSession,
    current_user: CurrentUser,
):
    await session_service.logout_all(
        db=db,
        user_id=current_user.id,
    )

    return Response(status_code=204)


@router.get(
    "/sessions",
    response_model=list[SessionResponse],
)
async def get_sessions(
    db: DatabaseSession,
    current_user: CurrentUser,
):
    return await session_service.get_sessions(
        db=db,
        user_id=current_user.id,
    )


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_session(
    session_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    await session_service.logout(
        db=db,
        session_id=session_id,
        user_id=current_user.id,
    )

    return Response(status_code=204)


@router.get(
    "/me",
    response_model=UserResponse,
)
async def get_me(
    current_user: CurrentUser,
):
    return UserResponse.model_validate(current_user)
