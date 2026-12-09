from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    async def get_by_email(
        self,
        db: AsyncSession,
        email: str,
    ) -> User | None:

        query = select(User).where(User.email == email.lower())

        result = await db.execute(query)

        return result.scalar_one_or_none()

    async def get_by_id(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> User | None:

        return await db.get(User, user_id)

    async def create(
        self,
        db: AsyncSession,
        full_name: str,
        email: str,
        password_hash: str,
    ) -> User:

        user = User(
            full_name=full_name,
            email=email.lower(),
            password_hash=password_hash,
        )

        db.add(user)

        await db.flush()
        await db.refresh(user)

        return user


user_repository = UserRepository()
