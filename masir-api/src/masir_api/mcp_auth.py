"""Who is calling an MCP tool, and whether an agent may act without asking a person first.

A tool never takes the person's id or a "the human agreed" flag as an argument: both come from Core.
"""

from typing import Any

from fastapi import HTTPException
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from masir_api.core_auth import Principal, check_scope, verify
from masir_api.core_client import CoreError, get_core_client


def allowed(principal: Principal, scope: str) -> None:
    try:
        check_scope(principal, scope)
    except HTTPException as exc:
        raise ToolError(f"forbidden: {exc.detail}") from exc


async def caller(ctx: Context, scope: str | None) -> Principal:
    """The same token and scope check as the REST route the tool mirrors. ``None``: the scope is checked later."""
    request = ctx.request_context.request
    header = request.headers.get("authorization", "") if request is not None else ""
    if request is None or not header.lower().startswith("bearer "):
        raise ToolError("unauthenticated: sign in with Resana first")
    try:
        principal = await verify(header[7:], request.headers.get("x-resana-org"))
    except HTTPException as exc:
        raise ToolError(f"{'forbidden' if exc.status_code == 403 else 'unauthenticated'}: {exc.detail}") from exc
    if principal.kind == "service":
        raise ToolError("forbidden: a service cannot act as a person")
    if scope is not None:
        allowed(principal, scope)
    return principal


def asked(ctx: Context) -> dict[str, Any]:
    """The arguments as they arrived. The person approves these, so Core has to be asked about exactly these."""
    return dict((ctx.request_context.params or {}).get("arguments") or {})


async def outward_gate(
    principal: Principal, *, tool: str, summary: str, payload: dict[str, Any], kind: str | None = None
) -> dict[str, Any] | None:
    """``None`` when the tool may act. Otherwise the answer to return instead of acting.

    A person using their own token acts for themselves. An agent asks Core, which allows the action, denies
    it or wants a person's approval; once approved, Core allows the same action one time.
    """
    if principal.agent is None:
        return None
    core = get_core_client()
    try:
        decision, approved = await core.policy(
            agent=principal.agent,
            subject=principal.sub,
            action=tool,
            org_id=principal.org_id,
            tool_class=kind,
            run_id=principal.run_id,
            content=payload,
        )
        if decision == "allow":
            # an agent set to act alone skips the question, but what reaches others needs this person's own yes
            return {"status": "needs_person"} if kind == "outward" and not approved else None
        if decision == "deny":
            raise ToolError("forbidden: the autonomy policy does not allow this")
        approval = await core.request_approval(
            agent=principal.agent,
            subject=principal.sub,
            action=tool,
            summary=summary,
            payload=payload,
            org_id=principal.org_id,
        )
    except CoreError as exc:
        # never act when the policy cannot be read
        raise ToolError(f"unavailable: {exc.detail}") from exc
    return {"status": "pending_approval", "approval_id": approval}
