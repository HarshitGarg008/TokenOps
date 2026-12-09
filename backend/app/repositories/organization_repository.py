import re
import secrets
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import OrganizationRole
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember


class OrganizationRepository:
    @staticmethod
    def generate_slug(name: str) -> str:

        slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            name.lower(),
        ).strip("-")

        slug = slug[:130].rstrip("-") or "org"

        suffix = secrets.token_hex(6)

        return f"{slug}-{suffix}"

    async def create(
        self,
        db: AsyncSession,
        name: str,
    ) -> Organization:

        organization = Organization(
            name=name,
            slug=self.generate_slug(name),
        )

        db.add(organization)

        await db.flush()
        await db.refresh(organization)

        return organization

    async def add_member(
        self,
        db: AsyncSession,
        organization_id: UUID,
        user_id: UUID,
        role: OrganizationRole,
    ) -> OrganizationMember:

        member = OrganizationMember(
            organization_id=organization_id,
            user_id=user_id,
            role=role.value,
        )

        db.add(member)

        await db.flush()

        return member


organization_repository = OrganizationRepository()
