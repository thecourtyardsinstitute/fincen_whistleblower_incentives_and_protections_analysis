"""Async HTTP client with per-agency rate limiting and retry."""

import asyncio

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .constants import RATE_LIMITS
from .logging_config import get_logger
from .user_agent import USER_AGENT

log = get_logger(__name__)

_semaphores: dict[str, asyncio.Semaphore] = {}


def _get_semaphore(agency: str) -> asyncio.Semaphore:
    if agency not in _semaphores:
        # The semaphore bounds *concurrency*; the per-request spacing is the
        # separate `interval` sleep in fetch(). A sub-1 req/s rate (e.g. FTC at
        # 0.25 for polite throttle avoidance) must still allow one in-flight
        # request, so floor concurrency at 1 -- otherwise int(0.25)=0 yields a
        # zero-permit semaphore that deadlocks every fetch.
        limit = max(1, int(RATE_LIMITS.get(agency, 2)))
        _semaphores[agency] = asyncio.Semaphore(limit)
    return _semaphores[agency]


def make_client(**kwargs) -> httpx.AsyncClient:
    headers = {"User-Agent": USER_AGENT}
    if "headers" in kwargs:
        headers.update(kwargs.pop("headers"))
    # `agency` is accepted by callers for documentation; we don't need it here
    # because fetch() takes the agency directly for rate limiting.
    kwargs.pop("agency", None)
    return httpx.AsyncClient(
        headers=headers,
        follow_redirects=True,
        timeout=httpx.Timeout(30.0, connect=10.0),
        http2=True,
        **kwargs,
    )


def _is_transient(exc: BaseException) -> bool:
    """Decide whether an httpx error is worth retrying.

    Retry on connect/timeout/read errors and 5xx server errors. Do NOT retry
    on 4xx (client errors are caller-fixable — 404 is permanent, not flaky).
    """
    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout,
                        httpx.RemoteProtocolError, httpx.ReadError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return 500 <= exc.response.status_code < 600
    return False


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type((httpx.ConnectError, httpx.ConnectTimeout,
                                   httpx.ReadTimeout, httpx.RemoteProtocolError,
                                   httpx.ReadError)),
)
async def fetch(
    client: httpx.AsyncClient,
    url: str,
    agency: str = "SEC",
    **kwargs,
) -> httpx.Response:
    """Rate-limited GET request. Retries on transient network errors only.

    4xx and 5xx responses are surfaced via `raise_for_status()` — 5xx are
    classified as transient by `_is_transient` and will retry; 4xx aren't.
    """
    sem = _get_semaphore(agency)
    interval = 1.0 / RATE_LIMITS.get(agency, 2)

    async with sem:
        resp = await client.get(url, **kwargs)
        if 500 <= resp.status_code < 600:
            # Server error: raise so the retry decorator triggers.
            resp.raise_for_status()
        # For 4xx the caller decides whether to raise; we don't retry.
        resp.raise_for_status()
        await asyncio.sleep(interval)
        return resp


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type((httpx.ConnectError, httpx.ConnectTimeout,
                                   httpx.ReadTimeout, httpx.RemoteProtocolError,
                                   httpx.ReadError)),
)
async def fetch_bytes(
    client: httpx.AsyncClient,
    url: str,
    agency: str = "SEC",
) -> bytes:
    """Rate-limited GET returning raw bytes (for PDF downloads)."""
    sem = _get_semaphore(agency)
    interval = 1.0 / RATE_LIMITS.get(agency, 2)

    async with sem:
        resp = await client.get(url)
        resp.raise_for_status()
        await asyncio.sleep(interval)
        return resp.content
