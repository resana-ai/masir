"""The only way Masir opens a page of another site.

It says who it is, follows robots.txt, waits between requests, stops at a size limit, and never reaches an address
inside our own network: the name is resolved here and the request goes to that very address, so it cannot change
between the check and the request.
"""

import asyncio
import ipaddress
import socket
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from masir_api.sources.robots import Robots

AGENT = "MasirCatalogue"
USER_AGENT = f"{AGENT}/1.0 (reads robots.txt)"
PAUSE = 1.0
PAGE_BYTES = 3_000_000
Resolver = Callable[[str], Awaitable[list[str]]]


class Refused(Exception):
    """A page was not read. ``code``: address, robots, unreachable, status, gone, too-large, format."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(detail or code)
        self.code = code


async def resolve(host: str) -> list[str]:
    found = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return sorted({str(row[4][0]) for row in found}, key=lambda address: ":" in address)


class Guarded(httpx.AsyncBaseTransport):
    """Connects to the checked address, with the certificate still checked against the name."""

    def __init__(self, resolver: Resolver = resolve, inner: httpx.AsyncBaseTransport | None = None) -> None:
        self.resolver = resolver
        self.inner = inner or httpx.AsyncHTTPTransport(retries=0)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if request.url.scheme != "https" or request.url.port not in (None, 443) or request.url.userinfo:
            raise Refused("address", "Only plain https addresses are read")
        try:
            addresses = await self.resolver(host)
        except OSError as exc:
            raise Refused("unreachable", "The name of the site was not found") from exc
        if not addresses or not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses):
            raise Refused("address", "This address is not on the public web")
        request.extensions = {**request.extensions, "sni_hostname": host}
        request.url = request.url.copy_with(host=addresses[0])
        return await self.inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self.inner.aclose()


@dataclass(frozen=True)
class Page:
    url: str
    text: str
    unchanged: bool = False
    etag: str | None = None
    modified: str | None = None


class Reader:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None, pause: float = PAUSE) -> None:
        self._http = httpx.AsyncClient(
            transport=transport or Guarded(),
            headers={"User-Agent": USER_AGENT, "Accept-Language": "fa, en;q=0.8"},
            timeout=httpx.Timeout(25, connect=10),
            trust_env=False,
        )
        self._pause = pause
        self._robots: dict[str, Robots] = {}
        self._last: dict[str, float] = {}

    async def aclose(self) -> None:
        await self._http.aclose()

    async def page(
        self, url: str, *, limit: int = PAGE_BYTES, etag: str | None = None, modified: str | None = None
    ) -> Page:
        headers = {k: v for k, v in (("If-None-Match", etag), ("If-Modified-Since", modified)) if v}
        for _ in range(4):
            target = httpx.URL(url)
            rules = await self._rules(target)
            if not rules.allows(target.raw_path.decode()):
                raise Refused("robots", "The site asks programs not to read this address")
            status, page, onward = await self._ask(target, headers, limit, max(self._pause, min(rules.delay, 30)))
            if onward:
                url = urljoin(url, onward)
                continue
            if status == 304:
                return Page(url, "", unchanged=True, etag=etag, modified=modified)
            if status in (404, 410):
                raise Refused("gone", f"The site answered {status}")
            if status != 200:
                raise Refused("status", f"The site answered {status}")
            return page
        raise Refused("status", "Too many redirects")

    async def _rules(self, url: httpx.URL) -> Robots:
        """No robots.txt means no rules. A site that cannot say what it allows is not read."""
        if url.host not in self._robots:
            address, status, page = httpx.URL(f"https://{url.host}/robots.txt"), 0, Page("", "")
            for _ in range(4):
                status, page, onward = await self._ask(address, {}, 512_000, self._pause)
                if not onward:
                    break
                address = address.join(onward)
            if status >= 500 or status == 429 or status < 200:
                raise Refused("unreachable", "robots.txt could not be read")
            self._robots[url.host] = Robots(page.text if status == 200 else "", AGENT)
        return self._robots[url.host]

    async def _ask(
        self, url: httpx.URL, headers: dict[str, str], limit: int, pause: float
    ) -> tuple[int, Page, str | None]:
        wait = self._last.get(url.host, 0.0) + pause - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with self._http.stream("GET", url, headers=headers, follow_redirects=False) as answer:
                if answer.is_redirect:
                    return answer.status_code, Page("", ""), answer.headers.get("location")
                body = bytearray()
                async for part in answer.aiter_bytes():
                    body += part
                    if len(body) > limit:
                        raise Refused("too-large", "The page is larger than Masir reads")
                text = body.decode(answer.encoding or "utf-8", "replace")
                page = Page(str(url), text, False, answer.headers.get("etag"), answer.headers.get("last-modified"))
                return answer.status_code, page, None
        except httpx.HTTPError as exc:
            raise Refused("unreachable", type(exc).__name__) from exc
        finally:
            self._last[url.host] = time.monotonic()
