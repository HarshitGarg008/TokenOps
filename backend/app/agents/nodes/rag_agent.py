from app.agents.llm import cost_to_microusd
from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class RAGAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("rag_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        if len(state["objective"]) > 2000:
            return AgentResult(
                content=(
                    "The knowledge query exceeds "
                    "the supported 2000-character limit."
                ),
                errors=[
                    self.build_error(
                        error_type="QueryTooLong",
                        message="Knowledge query too long",
                    )
                ],
            )

        result = await self.execute_tool(
            state=state,
            tool_name="query_knowledge",
            arguments={
                "question": state["objective"],
                "top_k": 5,
            },
        )

        if not result["success"]:
            return AgentResult(
                content=(
                    "The knowledge base query failed. "
                    "A grounded answer is unavailable."
                ),
                tool_results=[result],
                errors=[
                    self.build_error(
                        error_type="KnowledgeQueryFailure",
                        message=(
                            result["error"]
                            or "Knowledge query failed"
                        ),
                    )
                ],
            )

        data = result["result"]

        answer = str(
            data.get("answer", "No answer available.")
        )

        sources = data.get("sources", [])
        cited_ids = data.get("cited_source_ids", [])

        references = []

        for source in sources:
            if source["source_id"] not in cited_ids:
                continue

            page = source.get("page_number")

            reference = (
                f"[{source['source_id']}] "
                f"{source['filename']}"
            )

            if page is not None:
                reference += f", page {page}"

            references.append(reference)

        if references:
            answer += (
                "\n\nSources:\n"
                + "\n".join(references)
            )

        return AgentResult(
            content=answer,
            tool_results=[result],
            prompt_tokens=int(
                data.get("embedding_tokens", 0)
            ) + int(
                data.get("generation_prompt_tokens", 0)
            ),
            completion_tokens=int(
                data.get("generation_completion_tokens", 0)
            ),
            cost_microusd=(
                cost_to_microusd(
                    data.get("embedding_cost_usd")
                )
                + cost_to_microusd(
                    data.get("generation_cost_usd")
                )
            ),
            unknown_cost_calls=int(
                data.get("total_cost_usd") is None
            ),
        )