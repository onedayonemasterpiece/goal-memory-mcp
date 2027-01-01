"""Synthetic tests for generating the private Kaggle WSS worker notebook."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts.create_gmlab_kaggle_kernel import KERNEL_ID, build


class PrivateKernelBuilderTests(unittest.TestCase):
    def test_builds_private_internet_enabled_notebook_without_disclosing_token(self) -> None:
        token = "synthetic-only-token-" + "x" * 48
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            token_file = root / "worker.env"
            token_file.write_text(f"GOAL_MEMORY_LAB_WORKER_TOKEN={token}\n", encoding="utf-8")
            os.chmod(token_file, 0o600)
            output = root / "private-kernel"

            result = build(token_file, output)
            metadata = json.loads((output / "kernel-metadata.json").read_text(encoding="utf-8"))
            notebook = json.loads((output / "worker.ipynb").read_text(encoding="utf-8"))
            source = "".join(notebook["cells"][0]["source"])

            self.assertEqual(metadata["id"], KERNEL_ID)
            self.assertEqual(metadata["is_private"], "true")
            self.assertEqual(metadata["enable_internet"], "true")
            self.assertEqual(metadata["kernel_type"], "notebook")
            self.assertEqual(notebook["cells"][0]["id"], "gmlab-wss-worker")
            self.assertIn("await run_worker()", source)
            self.assertIn("MAX_RUNTIME_SECONDS = 3600", source)
            self.assertEqual(result["runtime_timeout_seconds"], 3600)
            self.assertNotIn("asyncio.run(run_worker())", source)
            self.assertIn("wss://identity.kenigevents.ru/goal-memory-lab/kaggle/ws", source)
            self.assertIn(token, source)
            self.assertNotIn(token, json.dumps(result))
            self.assertFalse((output / "worker.env").exists())
            self.assertTrue(result["worker_token_embedded_in_private_notebook_source"])
            self.assertTrue((output / "worker.ipynb").stat().st_mode & 0o600 == 0o600)

    def test_refuses_world_readable_worker_token_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            token_file = root / "worker.env"
            token_file.write_text("GOAL_MEMORY_LAB_WORKER_TOKEN=" + "x" * 48 + "\n", encoding="utf-8")
            os.chmod(token_file, 0o644)
            with self.assertRaisesRegex(RuntimeError, "mode 0600"):
                build(token_file, root / "kernel")


if __name__ == "__main__":
    unittest.main()
