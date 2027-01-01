"""Pure tests for safe additive installation-script rendering."""
from __future__ import annotations

import unittest

from scripts.install_goal_memory_mcp_lab import MARKER, ROUTE, render_edge


BASE = """worker_processes auto;
http {
    server {
        listen 443 ssl;
        server_name unrelated.example;
        location / {
            proxy_pass http://127.0.0.1:8000;
        }
    }
    server {
        listen 443 ssl;
        server_name identity.kenigevents.ru;
        location / {
            proxy_pass http://127.0.0.1:8780;
        }
    }
}
"""


class RenderEdgeTests(unittest.TestCase):
    def test_inserts_only_in_identity_vhost_before_fallback(self) -> None:
        result = render_edge(BASE)
        self.assertIn(ROUTE, result)
        identity_start = result.index("server_name identity.kenigevents.ru;")
        unrelated_start = result.index("server_name unrelated.example;")
        self.assertGreater(result.index(MARKER), identity_start)
        self.assertLess(result.index(MARKER), result.index("\n        location / {", identity_start))
        self.assertLess(result.index("server_name unrelated.example;"), unrelated_start + 1)
        self.assertEqual(result.count(MARKER), 1)

    def test_is_idempotent_for_exact_existing_route(self) -> None:
        first = render_edge(BASE)
        self.assertEqual(render_edge(first), first)

    def test_refuses_to_replace_a_different_marked_route(self) -> None:
        changed = BASE.replace(
            "        location / {",
            f"        {MARKER}\n        location ^~ /goal-memory-lab/ {{ return 410; }}\n        location / {{",
            1,
        )
        with self.assertRaisesRegex(RuntimeError, "marker differs"):
            render_edge(changed)

    def test_refuses_missing_identity_vhost(self) -> None:
        with self.assertRaises(ValueError):
            render_edge("http { server { server_name other.example; location / { } } }")


if __name__ == "__main__":
    unittest.main()
