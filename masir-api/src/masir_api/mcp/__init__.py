"""Masir's MCP server at ``/mcp/`` (Streamable HTTP, stateless, JSON). Core's gateway is the usual caller."""

import os
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp

from masir_api import __version__
from masir_api.core_auth import issuer
from masir_api.mcp.actions import add_actions
from masir_api.mcp.actions import tools as classes
from masir_api.mcp.tools import SCOPES, register
from masir_api.mcp.waiting import once_each
from masir_api.mcp_auth import caller

router = APIRouter(include_in_schema=False)


def _api_url() -> str:
    return os.environ.get("MASIR_API_URL", "http://localhost:9350").rstrip("/")


def allowed_hosts() -> list[str]:
    """Host headers the MCP endpoint answers to. ``MCP_ALLOWED_HOSTS`` adds internal service names."""
    extra = os.environ.get("MCP_ALLOWED_HOSTS", "").split(",")
    hosts = [urlsplit(_api_url()).netloc, "localhost:*", "127.0.0.1:*", *(host.strip() for host in extra)]
    return [host for host in dict.fromkeys(hosts) if host]


@router.get("/.well-known/oauth-protected-resource")
@router.get("/.well-known/oauth-protected-resource/mcp")
async def protected_resource() -> dict[str, Any]:
    """RFC 9728: Resana Core is the authorization server."""
    return {
        "resource": f"{_api_url()}/mcp/",
        "authorization_servers": [issuer()],
        "scopes_supported": sorted(set(SCOPES.values())),
        "bearer_methods_supported": ["header"],
        "resource_name": "Masir",
    }


class Server(MCPServer[Any]):
    """Every tool that changes something does so once for each ``Idempotency-Key``."""

    def add_tool(self, fn: Callable[..., Any], name: str | None = None, *args: Any, **kwargs: Any) -> None:
        name = name or fn.__name__
        # Custom tools require the same grant on a repeat as on the first call.
        # Generated actions perform their own page/assistant checks before replay.
        if name in SCOPES and classes()[name] != "read":
            fn = once_each(name, fn, lambda ctx: caller(ctx, SCOPES[name]))
        super().add_tool(fn, name, *args, **kwargs)


def build_mcp() -> tuple[MCPServer[Any], ASGIApp]:
    server: MCPServer[Any] = Server(
        "masir",
        version=__version__,
        instructions=(
            "Masir plans how a person learns the skills of a target role. A new plan is a draft until the person "
            "starts it. Ids come from the list and find tools; never invent one. An answer with needs_person or "
            "pending_approval means that nothing has happened yet: say so and give the link. After a change, say "
            "what changed and how to undo it. A long list comes in parts: `shown` says which rows an answer holds, and "
            "`more` how to get the others. Coverage of a role's requirements is never a chance of being hired; "
            "do not present it as one."
        ),
    )
    register(server)
    add_actions(server)
    app = server.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=allowed_hosts()),
    )
    return server, app
