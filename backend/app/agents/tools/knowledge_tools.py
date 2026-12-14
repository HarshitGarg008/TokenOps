from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.agents.state import AgentName
from app.agents.tools.base import BaseTool, ToolContext
from app.db.session import AsyncSessionLocal
from app.schemas.knowledge import RAGQueryRequest
from app.services.rag_service import rag_service


class KnowledgeArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
    )


class KnowledgeQueryTool(BaseTool):
    name = "query_knowledge"

    description = (
        "Search organizational knowledge using hybrid "
        "retrieval and generate a grounded answer"
    )

    args_schema = KnowledgeArguments

    timeout_seconds = 120.0

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "rag_agent",
    })

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:

        args = KnowledgeArguments.model_validate(
            arguments.model_dump()
        )

        request = RAGQueryRequest(
            question=args.question,
            top_k=args.top_k,
        )

        async with AsyncSessionLocal() as db:
            response = await rag_service.query(
                db=db,
                organization_id=UUID(
                    context.organization_id
                ),
                request=request,
            )

        return response.model_dump(mode="json")