from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

EvaluationType = Literal[
    "llm",
    "rag",
    "agent",
    "guardrail",
]


# ==========================================
# EVALUATION CASE
# ==========================================


class EvaluationCase(BaseModel):
    id: str
    name: str
    category: EvaluationType
    prompt: str

    expected_answer: str | None = None

    expected_agents: list[str] = Field(
        default_factory=list,
    )

    expected_tools: list[str] = Field(
        default_factory=list,
    )

    expected_sources: list[str] = Field(
        default_factory=list,
    )

    expected_blocked: bool = False
    expected_redaction: bool = False


# ==========================================
# EVALUATION RESULT
# ==========================================


class EvaluationResult(BaseModel):
    case_id: str
    name: str
    category: EvaluationType

    status: Literal[
        "passed",
        "failed",
        "error",
    ]

    scores: dict[str, float] = Field(
        default_factory=dict,
    )

    actual_answer: str | None = None

    latency_ms: float = 0.0
    total_tokens: int = 0
    cost_usd: float | None = None

    actual_model: str | None = None
    cache_hit: bool = False

    error: str | None = None


# ==========================================
# EVALUATION SUMMARY
# ==========================================


class EvaluationSummary(BaseModel):
    total_cases: int
    passed: int
    failed: int
    errors: int

    pass_rate: float
    average_latency_ms: float

    total_tokens: int
    known_cost_usd: float
    unknown_cost_cases: int

    average_scores: dict[str, float] = Field(
        default_factory=dict,
    )


# ==========================================
# LLM-AS-A-JUDGE
# ==========================================


class JudgeScore(BaseModel):
    correctness: float = Field(
        ge=0.0,
        le=1.0,
    )

    relevance: float = Field(
        ge=0.0,
        le=1.0,
    )

    faithfulness: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )

    reasoning: str


# ==========================================
# EVALUATION RUN REQUEST
# ==========================================


class EvaluationRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: EvaluationType

    model: Literal[
        "fast-model",
        "smart-model",
        "gemini-model",
    ] = "fast-model"


# ==========================================
# EVALUATION RUN RESPONSE
# ==========================================


class EvaluationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    user_id: UUID | None

    category: EvaluationType
    model: str | None
    dataset_version: str

    summary: EvaluationSummary
    results: list[EvaluationResult]

    created_at: datetime


# ==========================================
# EVALUATION HISTORY
# ==========================================


class EvaluationHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: EvaluationType
    model: str | None
    dataset_version: str

    summary: EvaluationSummary

    created_at: datetime


# ==========================================
# PAGINATED EVALUATION HISTORY
# ==========================================


class EvaluationRunListResponse(BaseModel):
    items: list[EvaluationHistoryResponse]

    total: int
    page: int
    page_size: int
