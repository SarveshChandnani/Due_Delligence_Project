# app/core/gate.py
import secrets
from starlette.responses import JSONResponse


class ApiKeyGate:
    """Demo-only shared secret. Replace with real authentication before real users."""

    def __init__(self, app, key: str, exempt=("/health",)):
        self.app, self.key, self.exempt = app, key.encode(), exempt

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] not in self.exempt:
            supplied = dict(scope["headers"]).get(b"x-api-key", b"")
            if not secrets.compare_digest(supplied, self.key):
                await JSONResponse({"detail": "Unauthorized"}, status_code=401)(scope, receive, send)
                return
        await self.app(scope, receive, send)