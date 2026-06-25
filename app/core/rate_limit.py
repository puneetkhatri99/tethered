from collections import defaultdict, deque
from collections.abc import Callable
from time import monotonic

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import RateLimitException


_buckets: dict[str, deque[float]] = defaultdict(deque)


def rate_limit(name: str, *, limit: int, window_seconds: int) -> Callable[[Request], None]:
    async def dependency(request: Request) -> None:
        if not get_settings().auth_rate_limit_enabled:
            return

        forwarded_for = request.headers.get("x-forwarded-for")
        ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else None
        client_id = ip_address or (request.client.host if request.client else "unknown")
        key = f"{name}:{client_id}"
        now = monotonic()
        bucket = _buckets[key]

        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()

        if len(bucket) >= limit:
            raise RateLimitException()

        bucket.append(now)

    return dependency
