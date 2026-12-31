"""Process-local admission for Goal Memory's asynchronous indexing work.

The wait list contains only opaque permit waiters. Durable memory records and
indexing state remain in Goal Memory PostgreSQL; no payload or job is queued
here, and no RKB queue, worker, model or database is imported.
"""
from __future__ import annotations

import asyncio
from collections import deque
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator


class IndexingBackpressureError(RuntimeError):
    """Raised when the bounded indexing waiter capacity is exhausted."""


@dataclass(frozen=True, slots=True)
class IndexingPermit:
    """A permit scoped to one admission controller instance."""

    sequence: int
    _owner: object = field(repr=False)


@dataclass(frozen=True, slots=True)
class IndexingAdmissionSnapshot:
    """Point-in-time resource accounting for one process-local controller."""

    active: int
    active_capacity: int
    waiting: int
    pending_capacity: int
    admitted: int
    released: int
    rejected: int


class IndexingAdmission:
    """FIFO, bounded concurrency gate for a single indexing runtime.

    Capacity values are mandatory inputs from the owning runtime. This class
    does not choose or copy RKB limits, persist work, run a worker, or retry a
    rejected admission. Callers must keep the durable source record in the
    canonical store and use the permit only while consuming compute capacity.
    """

    def __init__(self, *, max_active: int, max_pending: int) -> None:
        if (
            isinstance(max_active, bool)
            or not isinstance(max_active, int)
            or max_active < 1
        ):
            raise ValueError("max_active must be a positive integer")
        if (
            isinstance(max_pending, bool)
            or not isinstance(max_pending, int)
            or max_pending < 0
        ):
            raise ValueError("max_pending must be a non-negative integer")

        self._max_active = max_active
        self._max_pending = max_pending
        self._condition = asyncio.Condition()
        self._waiters: deque[object] = deque()
        self._active: dict[int, IndexingPermit] = {}
        self._owner = object()
        self._next_sequence = 1
        self._admitted = 0
        self._released = 0
        self._rejected = 0

    @asynccontextmanager
    async def acquire(self) -> AsyncIterator[IndexingPermit]:
        """Wait for one fair permit and release it on every exit path."""

        permit = await self._acquire()
        try:
            yield permit
        finally:
            await self._release(permit)

    async def snapshot(self) -> IndexingAdmissionSnapshot:
        """Return bounded active/waiting counts and cumulative permit totals."""

        async with self._condition:
            return IndexingAdmissionSnapshot(
                active=len(self._active),
                active_capacity=self._max_active,
                waiting=len(self._waiters),
                pending_capacity=self._max_pending,
                admitted=self._admitted,
                released=self._released,
                rejected=self._rejected,
            )

    async def _acquire(self) -> IndexingPermit:
        async with self._condition:
            if not self._waiters and len(self._active) < self._max_active:
                return self._issue_permit()

            if len(self._waiters) >= self._max_pending:
                self._rejected += 1
                raise IndexingBackpressureError(
                    "Goal Memory indexing admission capacity is exhausted."
                )

            waiter = object()
            self._waiters.append(waiter)
            try:
                await self._condition.wait_for(
                    lambda: (
                        self._waiters[0] is waiter
                        and len(self._active) < self._max_active
                    )
                )
            except BaseException:
                self._waiters.remove(waiter)
                self._condition.notify_all()
                raise

            self._waiters.popleft()
            permit = self._issue_permit()
            self._condition.notify_all()
            return permit

    def _issue_permit(self) -> IndexingPermit:
        permit = IndexingPermit(self._next_sequence, self._owner)
        self._next_sequence += 1
        self._active[permit.sequence] = permit
        self._admitted += 1
        return permit

    async def _release(self, permit: IndexingPermit) -> None:
        async with self._condition:
            if self._active.get(permit.sequence) != permit:
                raise RuntimeError("Indexing permit is not active in this controller.")
            del self._active[permit.sequence]
            self._released += 1
            self._condition.notify_all()
