import asyncio
from functools import wraps
from time import perf_counter

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from app.observability.metrics import (
    AGENT_EXECUTIONS,
    EVALUATION_CASES,
    LLM_COST,
    LLM_REQUESTS,
    LLM_TOKENS,
    LLM_UNKNOWN_COST,
    OPERATION_DURATION,
    OPERATION_TOTAL,
    RAG_RETRIEVED_CHUNKS,
    TOOL_EXECUTIONS,
)

tracer = trace.get_tracer("tokenops.operations")


def record_gateway_response(response) -> None:
    LLM_REQUESTS.labels(cache_hit=str(response.cache_hit).lower()).inc()

    if response.cache_hit:
        return

    LLM_TOKENS.labels(token_type="prompt").inc(response.usage.prompt_tokens)

    LLM_TOKENS.labels(token_type="completion").inc(response.usage.completion_tokens)

    if response.estimated_cost_usd is None:
        LLM_UNKNOWN_COST.inc()

    else:
        LLM_COST.inc(max(0.0, response.estimated_cost_usd))


def record_result(operation, result, span) -> str:
    status = "success"

    if operation == "gateway.chat":
        record_gateway_response(result)

        span.set_attribute(
            "tokenops.cache_hit",
            result.cache_hit,
        )

    elif operation == "rag.query":
        RAG_RETRIEVED_CHUNKS.observe(result.retrieved_chunks)

    elif operation == "agent.node":
        steps = result.get("execution_steps", [])

        if steps:
            step = steps[-1]

            status = "error" if step["status"] == "failed" else "success"

            AGENT_EXECUTIONS.labels(
                agent=step["agent_name"],
                status=status,
            ).inc()

            span.set_attribute(
                "tokenops.agent",
                step["agent_name"],
            )

    elif operation == "agent.tool":
        status = "success" if result["success"] else "error"

        TOOL_EXECUTIONS.labels(status=status).inc()

    elif operation == "evaluation.case":
        EVALUATION_CASES.labels(
            category=result.category,
            status=result.status,
        ).inc()

        if result.status == "error":
            status = "error"

    elif operation in {
        "agent.workflow",
        "agent.resume",
    }:
        if result.status == "failed":
            status = "error"

        span.set_attribute(
            "tokenops.workflow.status",
            result.status,
        )

    return status


def observe(operation: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            started_at = perf_counter()
            status = "error"

            with tracer.start_as_current_span(
                operation,
                record_exception=False,
                set_status_on_exception=False,
            ) as span:
                try:
                    result = await func(
                        *args,
                        **kwargs,
                    )

                    status = record_result(
                        operation,
                        result,
                        span,
                    )

                    if status == "error":
                        span.set_status(Status(StatusCode.ERROR))

                    return result

                except asyncio.CancelledError:
                    status = "cancelled"
                    raise

                except Exception as exc:
                    span.set_attribute(
                        "error.type",
                        type(exc).__name__,
                    )

                    span.set_status(Status(StatusCode.ERROR))

                    raise

                finally:
                    OPERATION_TOTAL.labels(
                        operation=operation,
                        status=status,
                    ).inc()

                    OPERATION_DURATION.labels(
                        operation=operation,
                    ).observe(perf_counter() - started_at)

        return wrapper

    return decorator
