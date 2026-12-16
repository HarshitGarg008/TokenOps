from functools import wraps

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.fastapi import (
    FastAPIInstrumentor,
)
from opentelemetry.instrumentation.httpx import (
    HTTPXClientInstrumentor,
)
from opentelemetry.instrumentation.redis import (
    RedisInstrumentor,
)
from opentelemetry.instrumentation.sqlalchemy import (
    SQLAlchemyInstrumentor,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
)
from opentelemetry.sdk.trace.sampling import (
    ParentBased,
    TraceIdRatioBased,
)
from opentelemetry.trace import Status, StatusCode

from app.core.config import settings

tracer = trace.get_tracer("tokenops")

_provider: TracerProvider | None = None


def configure_tracing(app, engine) -> None:
    global _provider

    if not settings.OBSERVABILITY_ENABLED:
        return

    if _provider is not None:
        return

    resource = Resource.create(
        {
            "service.name": settings.OTEL_SERVICE_NAME,
            "service.version": settings.APP_VERSION,
            "deployment.environment.name": (settings.APP_ENV),
        }
    )

    _provider = TracerProvider(
        resource=resource,
        sampler=ParentBased(TraceIdRatioBased(settings.OTEL_TRACES_SAMPLER_ARG)),
    )

    exporter = OTLPSpanExporter(
        endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
        insecure=settings.OTEL_EXPORTER_OTLP_INSECURE,
        timeout=5,
    )

    _provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(_provider)

    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=_provider,
        excluded_urls="health,metrics",
    )

    HTTPXClientInstrumentor().instrument(
        tracer_provider=_provider,
    )

    SQLAlchemyInstrumentor().instrument(
        engine=engine.sync_engine,
        tracer_provider=_provider,
    )

    RedisInstrumentor().instrument(
        tracer_provider=_provider,
    )


def shutdown_tracing() -> None:
    if _provider is not None:
        _provider.shutdown()


def traced(name: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            with tracer.start_as_current_span(
                name,
                record_exception=False,
                set_status_on_exception=False,
            ) as span:
                try:
                    return await func(*args, **kwargs)

                except Exception as exc:
                    span.set_attribute(
                        "error.type",
                        type(exc).__name__,
                    )

                    span.set_status(Status(StatusCode.ERROR))
                    raise

        return wrapper

    return decorator
