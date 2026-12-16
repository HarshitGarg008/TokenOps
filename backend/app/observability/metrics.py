from prometheus_client import Counter, Histogram

OPERATION_TOTAL = Counter(
    "tokenops_operations_total",
    "Total completed TokenOps operations",
    ["operation", "status"],
)

OPERATION_DURATION = Histogram(
    "tokenops_operation_duration_seconds",
    "TokenOps operation duration in seconds",
    ["operation"],
    buckets=(
        0.005,
        0.01,
        0.025,
        0.05,
        0.1,
        0.25,
        0.5,
        1,
        2.5,
        5,
        10,
        30,
        60,
        120,
        300,
    ),
)

LLM_REQUESTS = Counter(
    "tokenops_llm_requests_total",
    "Successful LLM gateway responses",
    ["cache_hit"],
)

LLM_TOKENS = Counter(
    "tokenops_llm_tokens_total",
    "Tokens consumed by non-cached LLM responses",
    ["token_type"],
)

LLM_COST = Counter(
    "tokenops_llm_cost_usd_total",
    "Known LLM inference cost in USD",
)

LLM_UNKNOWN_COST = Counter(
    "tokenops_llm_unknown_cost_total",
    "LLM responses with unknown cost",
)

AGENT_EXECUTIONS = Counter(
    "tokenops_agent_executions_total",
    "Specialized agent executions",
    ["agent", "status"],
)

TOOL_EXECUTIONS = Counter(
    "tokenops_tool_executions_total",
    "Agent tool executions",
    ["status"],
)

RAG_RETRIEVED_CHUNKS = Histogram(
    "tokenops_rag_retrieved_chunks",
    "Number of retrieved chunks per RAG query",
    buckets=(0, 1, 2, 3, 5, 10, 20, 50),
)

EVALUATION_CASES = Counter(
    "tokenops_evaluation_cases_total",
    "Completed evaluation cases",
    ["category", "status"],
)
