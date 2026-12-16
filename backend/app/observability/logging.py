import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

from opentelemetry import trace

request_id_context: ContextVar[str] = ContextVar(
    "request_id",
    default="-",
)


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        span_context = trace.get_current_span().get_span_context()

        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_context.get(),
            "trace_id": (
                format(span_context.trace_id, "032x") if span_context.is_valid else None
            ),
            "span_id": (
                format(span_context.span_id, "016x") if span_context.is_valid else None
            ),
        }

        if record.exc_info:
            payload["exception_type"] = record.exc_info[0].__name__

        return json.dumps(
            payload,
            ensure_ascii=False,
        )


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()

    handler.setFormatter(JSONFormatter())

    root_logger = logging.getLogger()

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level.upper())

    for name in (
        "uvicorn",
        "uvicorn.error",
        "uvicorn.access",
    ):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
