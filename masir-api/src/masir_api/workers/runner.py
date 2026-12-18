"""What the three worker processes share."""

import asyncio
import logging
import os
import signal
from collections.abc import Awaitable, Callable

from masir_api.production import start as start_process

logger = logging.getLogger(__name__)


def run(main: Callable[[], Awaitable[None]]) -> None:
    start_process("%(asctime)s %(levelname)s %(name)s %(message)s")

    async def start() -> None:
        await main()

    asyncio.run(start())


def stopping() -> asyncio.Event:
    """Set when the process is asked to stop."""
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for number in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(number, stop.set)
    return stop


def kafka_bootstrap(worker: str) -> str | None:
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP") or None
    if bootstrap is None:
        logger.info("%s not started: KAFKA_BOOTSTRAP is not set", worker)
    return bootstrap
