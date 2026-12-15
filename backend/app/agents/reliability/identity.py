from uuid import UUID

from sqlalchemy import select

from app.core.permissions import OrganizationRole
from app.db.session import AsyncSessionLocal
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.user import User


class AgentAccessDeniedError(PermissionError):
    """Unauthorized agent execution or checkpoint access."""


def checkpoint_thread_id(
    *,
    organization_id: str,
    user_id: str,
    thread_id: str,
) -> str:
    return f"tokenops:{UUID(organization_id)}:{UUID(user_id)}:{UUID(thread_id)}"


async def authorize_agent_access(
    *,
    organization_id: str,
    user_id: str,
) -> None:
    async with AsyncSessionLocal() as db:
        statement = (
            select(OrganizationMember)
            .join(
                Organization,
                Organization.id == OrganizationMember.organization_id,
            )
            .join(
                User,
                User.id == OrganizationMember.user_id,
            )
            .where(
                OrganizationMember.organization_id == UUID(organization_id),
                OrganizationMember.user_id == UUID(user_id),
                Organization.is_active.is_(True),
                User.is_active.is_(True),
                OrganizationMember.role.in_(
                    [
                        OrganizationRole.OWNER,
                        OrganizationRole.ADMIN,
                    ]
                ),
            )
        )

        result = await db.execute(statement)

        if result.scalar_one_or_none() is None:
            raise AgentAccessDeniedError("Agent execution access denied")
