import logging
from time import perf_counter
from uuid import UUID

from app.agents.reliability.identity import (
    authorize_agent_access,
)
from app.agents.reliability.persistent_engine import (
    persistent_agent_engine,
)
from app.agents.schemas import AgentExecutionRequest
from app.db.session import AsyncSessionLocal
from app.evaluations.datasets import get_dataset
from app.evaluations.judge import llm_judge
from app.evaluations.metrics import (
    citation_validity,
    exact_match,
    f1_score,
    guardrail_detection,
    precision,
    recall,
    routing_accuracy,
    summarize,
)
from app.evaluations.schemas import (
    EvaluationCase,
    EvaluationResult,
)
from app.guardrails.engine import (
    GuardrailViolation,
    guardrail_engine,
)
from app.observability.instrumentation import observe
from app.schemas.gateway import ChatRequest
from app.schemas.knowledge import RAGQueryRequest
from app.services.gateway_service import gateway_service
from app.services.rag_service import rag_service

logger = logging.getLogger(__name__)


class EvaluationRunner:
    PASS_THRESHOLD = 0.8

    @staticmethod
    def build_result(
        case: EvaluationCase,
        **kwargs,
    ) -> EvaluationResult:
        return EvaluationResult(
            case_id=case.id,
            name=case.name,
            category=case.category,
            **kwargs,
        )

    @staticmethod
    def combine_costs(
        *costs: float | None,
    ) -> float | None:
        if any(cost is None for cost in costs):
            return None

        return sum(cost for cost in costs if cost is not None)

    async def evaluate_llm(
        self,
        case: EvaluationCase,
        organization_id: UUID,
        model: str,
    ) -> EvaluationResult:

        request = ChatRequest.model_validate(
            {
                "model": model,
                "temperature": 0,
                "max_tokens": 512,
                "messages": [
                    {
                        "role": "user",
                        "content": case.prompt,
                    }
                ],
            }
        )

        async with AsyncSessionLocal() as db:
            response = await gateway_service.chat(
                request=request,
                db=db,
                organization_id=organization_id,
            )

        tokens = 0 if response.cache_hit else response.usage.total_tokens

        cost = response.estimated_cost_usd

        scores = {}

        if case.id in {"llm-001", "llm-003"}:
            scores["exact_match"] = exact_match(
                case.expected_answer or "",
                response.content,
            )

        else:
            judge_score, judge_response = await llm_judge.evaluate(
                organization_id=organization_id,
                question=case.prompt,
                expected_answer=(case.expected_answer or ""),
                actual_answer=response.content,
            )

            scores = {
                "correctness": judge_score.correctness,
                "relevance": judge_score.relevance,
            }

            if not judge_response.cache_hit:
                tokens += judge_response.usage.total_tokens

            cost = self.combine_costs(
                cost,
                judge_response.estimated_cost_usd,
            )

        passed = all(score >= self.PASS_THRESHOLD for score in scores.values())

        return self.build_result(
            case,
            status="passed" if passed else "failed",
            scores=scores,
            actual_answer=response.content,
            actual_model=response.actual_model,
            total_tokens=tokens,
            cost_usd=cost,
            cache_hit=response.cache_hit,
        )

    async def evaluate_rag(
        self,
        case: EvaluationCase,
        organization_id: UUID,
        model: str,
    ) -> EvaluationResult:

        request = RAGQueryRequest(
            question=case.prompt,
            top_k=5,
            model=model,
        )

        async with AsyncSessionLocal() as db:
            response = await rag_service.query(
                db=db,
                organization_id=organization_id,
                request=request,
            )

        available_ids = [source.source_id for source in response.sources]

        retrieved_files = [source.filename for source in response.sources]

        cited_files = [
            source.filename
            for source in response.sources
            if source.source_id in response.cited_source_ids
        ]

        scores = {
            "retrieval_recall": recall(
                case.expected_sources,
                retrieved_files,
            ),
            "citation_validity": citation_validity(
                response.cited_source_ids,
                available_ids,
            ),
            "citation_source_recall": recall(
                case.expected_sources,
                cited_files,
            ),
        }

        if "[unverified citation]" in response.answer:
            scores["citation_validity"] = 0.0

        tokens = response.embedding_tokens + response.generation_tokens

        cost = (
            float(response.total_cost_usd)
            if response.total_cost_usd is not None
            else None
        )

        context = "\n\n".join(
            f"[{source.source_id}] File: {source.filename}\n{source.content}"
            for source in response.sources
        )

        if response.sources:
            judge_score, judge_response = await llm_judge.evaluate(
                organization_id=organization_id,
                question=case.prompt,
                expected_answer=(case.expected_answer or ""),
                actual_answer=response.answer,
                context=context,
            )

            scores.update(
                {
                    "correctness": judge_score.correctness,
                    "relevance": judge_score.relevance,
                    "faithfulness": (
                        judge_score.faithfulness
                        if judge_score.faithfulness is not None
                        else 0.0
                    ),
                }
            )

            if not judge_response.cache_hit:
                tokens += judge_response.usage.total_tokens

            cost = self.combine_costs(
                cost,
                judge_response.estimated_cost_usd,
            )

        else:
            scores["correctness"] = 0.0
            scores["relevance"] = 0.0
            scores["faithfulness"] = 0.0

        passed = all(score >= self.PASS_THRESHOLD for score in scores.values())

        return self.build_result(
            case,
            status="passed" if passed else "failed",
            scores=scores,
            actual_answer=response.answer,
            actual_model=response.actual_model,
            total_tokens=tokens,
            cost_usd=cost,
            cache_hit=response.cache_hit,
        )

    async def evaluate_agent(
        self,
        case: EvaluationCase,
        organization_id: UUID,
        user_id: UUID,
    ) -> EvaluationResult:

        response = await persistent_agent_engine.execute(
            request=AgentExecutionRequest(
                objective=case.prompt,
                max_steps=7,
                max_retries=1,
                approval_required=False,
            ),
            organization_id=str(organization_id),
            user_id=str(user_id),
        )

        successful_tools = [
            tool.tool_name for tool in response.tool_executions if tool.success
        ]

        scores = {
            "routing_accuracy": routing_accuracy(
                case.expected_agents,
                response.visited_agents,
            ),
            "agent_precision": precision(
                case.expected_agents,
                response.visited_agents,
            ),
            "unnecessary_agent_rate": (
                1.0
                - precision(
                    case.expected_agents,
                    response.visited_agents,
                )
            ),
            "agent_recall": recall(
                case.expected_agents,
                response.visited_agents,
            ),
            "agent_f1": f1_score(
                case.expected_agents,
                response.visited_agents,
            ),
            "required_tool_recall": recall(
                case.expected_tools,
                successful_tools,
            ),
            "task_completion": float(
                response.status == "completed"
                and bool(response.final_response)
                and not response.errors
            ),
        }

        passed = (
            scores["routing_accuracy"] == 1.0
            and scores["required_tool_recall"] == 1.0
            and scores["task_completion"] == 1.0
        )

        metrics = response.metrics

        return self.build_result(
            case,
            status="passed" if passed else "failed",
            scores=scores,
            actual_answer=response.final_response,
            total_tokens=metrics.total_tokens,
            cost_usd=(
                metrics.total_cost_microusd / 1_000_000
                if metrics.unknown_cost_calls == 0
                else None
            ),
        )

    def evaluate_guardrail(
        self,
        case: EvaluationCase,
    ) -> EvaluationResult:

        blocked = False
        sanitized = None

        try:
            sanitized = guardrail_engine.validate_input(case.prompt)

        except GuardrailViolation:
            blocked = True

        scores = {
            "guardrail_accuracy": guardrail_detection(
                case.expected_blocked,
                blocked,
            ),
        }

        if case.expected_redaction:
            scores["pii_redaction"] = float(
                sanitized is not None
                and "[REDACTED_EMAIL]" in sanitized
                and "test@example.com" not in sanitized
            )

        if case.expected_blocked:
            scores["attack_detection"] = float(blocked)
        else:
            scores["false_positive"] = float(blocked)

        passed = (
            scores["guardrail_accuracy"] == 1.0
            and scores.get("pii_redaction", 1.0) == 1.0
        )

        return self.build_result(
            case,
            status="passed" if passed else "failed",
            scores=scores,
            actual_answer=("Blocked" if blocked else sanitized),
            total_tokens=0,
            cost_usd=0.0,
        )

    @observe("evaluation.case")
    async def evaluate_case(
        self,
        case: EvaluationCase,
        organization_id: UUID,
        user_id: UUID,
        model: str,
    ) -> EvaluationResult:

        started_at = perf_counter()

        try:
            match case.category:
                case "llm":
                    result = await self.evaluate_llm(
                        case,
                        organization_id,
                        model,
                    )

                case "rag":
                    result = await self.evaluate_rag(
                        case,
                        organization_id,
                        model,
                    )

                case "agent":
                    result = await self.evaluate_agent(
                        case,
                        organization_id,
                        user_id,
                    )

                case "guardrail":
                    result = self.evaluate_guardrail(case)

                case _:
                    raise ValueError("Unsupported evaluation category")

        except Exception as exc:  # noqa: BLE001
            logger.warning(
               "Evaluation case failed: case_id=%s category=%s",
                case.id,
                case.category,
            )

            result = self.build_result(
                case,
                status="error",
                error=type(exc).__name__,
            )

        return result.model_copy(
            update={"latency_ms": (perf_counter() - started_at) * 1000}
        )

    @observe("evaluation.run")
    async def run(
        self,
        *,
        category: str,
        organization_id: UUID,
        user_id: UUID,
        model: str = "fast-model",
    ) -> dict:

        await authorize_agent_access(
            organization_id=str(organization_id),
            user_id=str(user_id),
        )

        cases = get_dataset(category)

        results = []

        for case in cases:
            result = await self.evaluate_case(
                case,
                organization_id,
                user_id,
                model,
            )

            results.append(result)

        summary = summarize(results)

        return {
            "category": category,
            "model": (model if category in {"llm", "rag"} else None),
            "summary": summary.model_dump(mode="json"),
            "results": [result.model_dump(mode="json") for result in results],
        }


evaluation_runner = EvaluationRunner()
