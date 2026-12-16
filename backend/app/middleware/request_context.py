from uuid import UUID, uuid4

from starlette.datastructures import Headers, MutableHeaders

from app.observability.logging import request_id_context


class RequestContextMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)

        incoming_id = headers.get("X-Request-ID")

        try:
            request_id = str(UUID(incoming_id or ""))
        except ValueError:
            request_id = str(uuid4())

        token = request_id_context.set(request_id)

        async def send_with_request_id(message):
            if message["type"] == "http.response.start":
                response_headers = MutableHeaders(scope=message)

                response_headers["X-Request-ID"] = request_id

            await send(message)

        try:
            await self.app(
                scope,
                receive,
                send_with_request_id,
            )

        finally:
            request_id_context.reset(token)
