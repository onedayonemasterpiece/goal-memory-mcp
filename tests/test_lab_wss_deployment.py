"""Pure tests for the additive Kaggle WSS Nginx route renderer."""
from __future__ import annotations

import unittest

from scripts.install_goal_memory_mcp_lab import ROUTE as HTTP_ROUTE
from scripts.upgrade_goal_memory_mcp_lab_wss import WSS_MARKER, WSS_ROUTE, render_wss_edge


BASE = """worker_processes auto;
http {
    server {
        listen 443 ssl;
        server_name identity.kenigevents.ru;
        location ^~ /goal-memory-lab/ {
            proxy_pass http://127.0.0.1:7321/;
            include /etc/nginx/proxy-common.conf;
            client_max_body_size 16k;
        }
        location / {
            proxy_pass http://127.0.0.1:8780;
        }
    }
}
"""


class RenderWssEdgeTests(unittest.TestCase):
    def test_inserts_exact_upgrade_route_before_general_lab_prefix(self) -> None:
        result = render_wss_edge(BASE)
        self.assertIn(WSS_ROUTE, result)
        self.assertEqual(result.count(WSS_MARKER), 1)
        self.assertLess(result.index(WSS_MARKER), result.index("location ^~ /goal-memory-lab/"))

    def test_is_idempotent_for_exact_existing_route(self) -> None:
        first = render_wss_edge(BASE)
        self.assertEqual(render_wss_edge(first), first)

    def test_uses_shared_proxy_common_websocket_headers_without_duplicates(self) -> None:
        self.assertIn("include /etc/nginx/proxy-common.conf;", WSS_ROUTE)
        self.assertNotIn("proxy_http_version", WSS_ROUTE)
        self.assertNotIn("proxy_set_header Upgrade", WSS_ROUTE)
        self.assertNotIn("proxy_set_header Connection", WSS_ROUTE)
        self.assertNotIn("proxy_buffering", WSS_ROUTE)
        self.assertNotIn("proxy_read_timeout", WSS_ROUTE)
        self.assertNotIn("proxy_send_timeout", WSS_ROUTE)

    def test_refuses_to_replace_a_different_marked_route(self) -> None:
        changed = BASE.replace(
            "        location ^~ /goal-memory-lab/ {",
            f'        {WSS_MARKER}\n        location = /goal-memory-lab/kaggle/ws {{ return 410; }}\n'
            "        location ^~ /goal-memory-lab/ {",
            1,
        )
        with self.assertRaisesRegex(RuntimeError, "WSS marker differs"):
            render_wss_edge(changed)

    def test_refuses_when_the_existing_lab_prefix_is_missing(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "Existing exact Lab HTTP route not found"):
            render_wss_edge("http { server { server_name identity.kenigevents.ru; } }")


if __name__ == "__main__":
    unittest.main()
