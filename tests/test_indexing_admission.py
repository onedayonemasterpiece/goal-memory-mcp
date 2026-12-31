from __future__ import annotations

import asyncio
import unittest

from goal_memory_mcp.indexing_admission import (
    IndexingAdmission,
    IndexingBackpressureError,
)


class IndexingAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_active_and_pending_capacity_are_bounded_and_visible(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=1)
        second_entered = asyncio.Event()
        release_second = asyncio.Event()

        async def second_worker() -> None:
            async with admission.acquire():
                second_entered.set()
                await release_second.wait()

        second: asyncio.Task[None] | None = None
        try:
            async with admission.acquire():
                second = asyncio.create_task(second_worker())
                await asyncio.sleep(0)
                waiting = await admission.snapshot()
                self.assertEqual(waiting.active, 1)
                self.assertEqual(waiting.active_capacity, 1)
                self.assertEqual(waiting.waiting, 1)
                self.assertEqual(waiting.pending_capacity, 1)

                with self.assertRaises(IndexingBackpressureError):
                    async with admission.acquire():
                        self.fail("over-capacity request must not be admitted")

                rejected = await admission.snapshot()
                self.assertEqual(rejected.active, 1)
                self.assertEqual(rejected.waiting, 1)
                self.assertEqual(rejected.rejected, 1)

            await asyncio.wait_for(second_entered.wait(), timeout=1)
            release_second.set()
            await second
        finally:
            release_second.set()
            if second is not None and not second.done():
                await second

        final = await admission.snapshot()
        self.assertEqual(final.active, 0)
        self.assertEqual(final.waiting, 0)
        self.assertEqual(final.admitted, 2)
        self.assertEqual(final.released, 2)
        self.assertEqual(final.rejected, 1)

    async def test_waiters_are_admitted_in_fifo_order(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=2)
        order: list[str] = []
        first_entered = asyncio.Event()
        second_entered = asyncio.Event()
        release_first = asyncio.Event()
        release_second = asyncio.Event()

        async def worker(
            name: str, entered: asyncio.Event, release: asyncio.Event
        ) -> None:
            async with admission.acquire():
                order.append(name)
                entered.set()
                await release.wait()

        first: asyncio.Task[None] | None = None
        second: asyncio.Task[None] | None = None
        try:
            async with admission.acquire():
                first = asyncio.create_task(
                    worker("first", first_entered, release_first)
                )
                await asyncio.sleep(0)
                second = asyncio.create_task(
                    worker("second", second_entered, release_second)
                )
                await asyncio.sleep(0)
                snapshot = await admission.snapshot()
                self.assertEqual(snapshot.waiting, 2)

            await asyncio.wait_for(first_entered.wait(), timeout=1)
            self.assertEqual(order, ["first"])
            release_first.set()
            await asyncio.wait_for(second_entered.wait(), timeout=1)
            self.assertEqual(order, ["first", "second"])
        finally:
            release_first.set()
            release_second.set()
            active_tasks = [task for task in (first, second) if task is not None]
            if active_tasks:
                await asyncio.gather(*active_tasks)

        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.active, 0)
        self.assertEqual(snapshot.waiting, 0)
        self.assertEqual(snapshot.admitted, 3)
        self.assertEqual(snapshot.released, 3)

    async def test_cancelled_waiter_is_removed_and_does_not_block_successor(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=2)
        next_entered = asyncio.Event()
        release_next = asyncio.Event()

        async def wait_for_permit() -> None:
            async with admission.acquire():
                next_entered.set()
                await release_next.wait()

        successor: asyncio.Task[None] | None = None
        async with admission.acquire():
            cancelled = asyncio.create_task(wait_for_permit())
            await asyncio.sleep(0)
            self.assertEqual((await admission.snapshot()).waiting, 1)
            cancelled.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await cancelled
            self.assertEqual((await admission.snapshot()).waiting, 0)

            successor = asyncio.create_task(wait_for_permit())
            await asyncio.sleep(0)
            self.assertEqual((await admission.snapshot()).waiting, 1)

        try:
            await asyncio.wait_for(next_entered.wait(), timeout=1)
            release_next.set()
            await successor
        finally:
            release_next.set()
            if successor is not None and not successor.done():
                await successor

        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.active, 0)
        self.assertEqual(snapshot.waiting, 0)
        self.assertEqual(snapshot.admitted, 2)
        self.assertEqual(snapshot.released, 2)

    async def test_permit_is_released_when_indexing_raises(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=0)

        with self.assertRaisesRegex(ValueError, "synthetic indexing failure"):
            async with admission.acquire():
                self.assertEqual((await admission.snapshot()).active, 1)
                raise ValueError("synthetic indexing failure")

        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.active, 0)
        self.assertEqual(snapshot.admitted, 1)
        self.assertEqual(snapshot.released, 1)

    async def test_active_permit_is_released_when_worker_is_cancelled(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=0)
        entered = asyncio.Event()
        never_release = asyncio.Event()

        async def worker() -> None:
            async with admission.acquire():
                entered.set()
                await never_release.wait()

        task = asyncio.create_task(worker())
        await asyncio.wait_for(entered.wait(), timeout=1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.active, 0)
        self.assertEqual(snapshot.admitted, 1)
        self.assertEqual(snapshot.released, 1)

    async def test_zero_pending_capacity_is_fail_fast(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=0)
        async with admission.acquire():
            with self.assertRaises(IndexingBackpressureError):
                async with admission.acquire():
                    self.fail("zero-pending controller must not admit a waiter")
        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.waiting, 0)
        self.assertEqual(snapshot.rejected, 1)
        self.assertEqual(snapshot.active, 0)

    def test_capacity_inputs_are_explicit_and_validated(self) -> None:
        for active in (0, -1, True, 1.5):
            with self.subTest(max_active=active):
                with self.assertRaises(ValueError):
                    IndexingAdmission(max_active=active, max_pending=0)  # type: ignore[arg-type]
        for pending in (-1, True, 1.5):
            with self.subTest(max_pending=pending):
                with self.assertRaises(ValueError):
                    IndexingAdmission(max_active=1, max_pending=pending)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
