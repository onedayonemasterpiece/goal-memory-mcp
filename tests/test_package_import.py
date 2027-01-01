"""Installation smoke test for the distributable package."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PackageInstallSmokeTest(unittest.TestCase):
    def test_package_installs_and_imports_in_clean_venv(self) -> None:
        with tempfile.TemporaryDirectory(prefix="goal-memory-mcp-") as temp_dir:
            venv_dir = Path(temp_dir) / "venv"
            subprocess.run(
                [sys.executable, "-m", "venv", str(venv_dir)],
                check=True,
                capture_output=True,
                text=True,
            )

            python = venv_dir / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            install = subprocess.run(
                [
                    str(python),
                    "-m",
                    "pip",
                    "install",
                    "--disable-pip-version-check",
                    str(PROJECT_ROOT),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                install.returncode,
                0,
                msg=f"package installation failed:\n{install.stdout}\n{install.stderr}",
            )

            verification_script = "\n".join(
                [
                    "import importlib.resources as resources",
                    "import goal_memory_mcp",
                    "import psycopg",
                    "import psycopg_pool",
                    "migration_dir = resources.files('goal_memory_mcp').joinpath('migrations')",
                    "packaged = sorted(",
                    "    item.name",
                    "    for item in migration_dir.iterdir()",
                    "    if item.is_file() and item.name.endswith('.sql')",
                    ")",
                    "expected = ['0001_runtime_identity.sql', '0002_goal_records.sql', '0003_runtime_data_directory.sql', '0004_memory_entries.sql', '0005_tenant_memberships.sql']",
                    "assert packaged[:len(expected)] == expected, packaged",
                    "print(goal_memory_mcp.__version__)",
                ]
            )
            imported = subprocess.run(
                [
                    str(python),
                    "-c",
                    verification_script,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                imported.returncode,
                0,
                msg=f"package import failed:\n{imported.stdout}\n{imported.stderr}",
            )
            self.assertEqual(imported.stdout.strip(), "0.1.0")


if __name__ == "__main__":
    unittest.main()
