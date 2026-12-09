from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.permissions import OrganizationRole
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    verify_password,
)
from app.repositories.organization_repository import (
    organization_repository,
)
from app.repositories.user_repository import user_repository
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.session_service import session_service


class AuthService:
    async def register(
        self,
        db: AsyncSession,
        request: RegisterRequest,
    ) -> RegisterResponse:

        email = str(request.email).lower()

        existing_user = await user_repository.get_by_email(
            db,
            email,
        )

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Registration could not be completed",
            )

        password_hash = await run_in_threadpool(
            hash_password,
            request.password.get_secret_value(),
        )

        try:
            user = await user_repository.create(
                db=db,
                full_name=request.full_name,
                email=email,
                password_hash=password_hash,
            )

            organization = await organization_repository.create(
                db=db,
                name=request.organization_name,
            )

            await organization_repository.add_member(
                db=db,
                organization_id=organization.id,
                user_id=user.id,
                role=OrganizationRole.OWNER,
            )

            response = RegisterResponse(
                user=UserResponse.model_validate(user),
                organization_id=organization.id,
                organization_name=organization.name,
                role=OrganizationRole.OWNER.value,
            )

            await db.commit()

            return response

        except IntegrityError as exc:
            await db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Registration could not be completed",
            ) from exc

        except Exception:
            await db.rollback()
            raise

    async def login(
        self,
        db: AsyncSession,
        request: LoginRequest,
        user_agent: str | None = None,
    ) -> TokenResponse:

        user = await user_repository.get_by_email(
            db,
            str(request.email).lower(),
        )

        stored_hash = user.password_hash if user else DUMMY_PASSWORD_HASH

        valid_password = await run_in_threadpool(
            verify_password,
            request.password.get_secret_value(),
            stored_hash,
        )

        if not user or not valid_password or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return await session_service.create_login_session(
            db=db,
            user_id=user.id,
            user_agent=user_agent,
        )


auth_service = AuthService()
