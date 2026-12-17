"""The catalogue of roles and their market demand. Public: it holds no personal data."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from masir_api.routes.deps import Session
from masir_api.schemas.neighbours import Openings
from masir_api.schemas.role import MarketDemandResponse, RoleDetailResponse, RoleListResponse
from masir_api.services.market_service import market_demand
from masir_api.services.neighbours import role_openings
from masir_api.services.role_service import RoleService

router = APIRouter(prefix="/api/v1/roles", tags=["roles"])


@router.get("")
async def get_roles(
    session: Session,
    q: Annotated[str | None, Query(max_length=200, description="Persian, English or Finglish")] = None,
    level: Literal["intern", "junior", "mid", "senior"] | None = None,
    category: Annotated[str | None, Query(max_length=100)] = None,
    esco_id: Annotated[str | None, Query(max_length=100)] = None,
    isco_code: Annotated[str | None, Query(max_length=20)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RoleListResponse:
    return await RoleService(session).search_roles(
        query_text=q, level=level, category=category, esco_id=esco_id, isco_code=isco_code, limit=limit, offset=offset
    )


@router.get("/{slug}")
async def get_role(slug: str, session: Session) -> RoleDetailResponse:
    """By slug or id."""
    return await RoleService(session).detail(slug)


@router.get("/{role_id}/market")
async def get_role_market_demand(role_id: str, session: Session) -> MarketDemandResponse:
    """Shares are left out while fewer than 30 postings were read."""
    return await market_demand(session, await RoleService(session).role(role_id))


@router.get("/{role_id}/openings")
async def get_role_openings(role_id: str, session: Session) -> Openings | None:
    """Open postings for the role in Jaryan, asked now; null when Jaryan is not registered or does not answer."""
    return await role_openings(session, role_id)
