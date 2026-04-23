import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

import structlog

T = TypeVar("T")

logger = structlog.get_logger(__name__)


async def retry_async(
    operation_name: str,
    func: Callable[[], Awaitable[T]],
    *,
    attempts: int,
    base_delay_seconds: float = 0.5,
    retry_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        try:
            return await func()
        except retry_exceptions as exc:
            last_error = exc
            if attempt == attempts:
                break

            delay = base_delay_seconds * (2 ** (attempt - 1))
            logger.warning(
                "retry.scheduled",
                operation=operation_name,
                attempt=attempt,
                next_delay_seconds=delay,
                error=str(exc),
            )
            await asyncio.sleep(delay)

    assert last_error is not None
    raise last_error
