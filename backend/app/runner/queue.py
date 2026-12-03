"""A bounded in-process queue for runner calls (the API server has 512 MB: nothing piles up).

At most `concurrent` programs are with the runner at once from this server; up to `waiting` more may wait their turn
for at most `wait_s` seconds. Anyone beyond that, or who waited too long, gets QueueFull straight away ("busy, try again
in a moment") instead of a request hanging on. Each waiting run holds only its own small request (code is capped)."""

import asyncio
from contextlib import asynccontextmanager


class QueueFull(Exception):
    pass


class RunQueue:
    def __init__(self, concurrent: int = 2, waiting: int = 8, wait_s: float = 20.0):
        self.concurrent = max(1, int(concurrent))
        self.max_waiting = max(0, int(waiting))
        self.wait_s = wait_s
        self.running = 0
        self.waiting = 0
        self.rejected = 0  # since this server started
        self._sem: asyncio.Semaphore | None = None

    def _semaphore(self) -> asyncio.Semaphore:
        if self._sem is None:
            self._sem = asyncio.Semaphore(self.concurrent)
        return self._sem

    def stats(self) -> dict[str, int]:
        return {"running": self.running, "waiting": self.waiting, "concurrent": self.concurrent,
                "maxWaiting": self.max_waiting, "rejected": self.rejected}  # fmt: skip

    @asynccontextmanager
    async def slot(self):
        sem = self._semaphore()
        if sem.locked() and self.waiting >= self.max_waiting:
            self.rejected += 1
            raise QueueFull
        self.waiting += 1
        try:
            await asyncio.wait_for(sem.acquire(), timeout=self.wait_s)
        except TimeoutError:
            self.rejected += 1
            raise QueueFull from None
        finally:
            self.waiting -= 1
        self.running += 1
        try:
            yield
        finally:
            self.running -= 1
            sem.release()
