"""Pure tests for the additive Kaggle WSS Nginx route renderer."""
from __future__ import annotations

import base64
import hashlib
import os
from pathlib import Path
import socketserver
import tempfile
import threading
import unittest

from scripts.install_goal_memory_mcp_lab import ROUTE as HTTP_ROUTE
from scripts.upgrade_goal_memory_mcp_lab_wss import (
    WS_PROTO_REQUIREMENT,
    WSS_MARKER,
    WSS_ROUTE,
    deployment_receipt_hash_fields,
    expected_original_backup_hashes,
    ensure_upgrade_backups,
    render_wss_edge,
    verify_websocket_upgrade,
    venv_python_executable,
)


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


class _HandshakeHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        request = bytearray()
        while b"\r\n\r\n" not in request:
            chunk = self.request.recv(1024)
            if not chunk:
                return
            request.extend(chunk)
        lines = bytes(request).decode("latin-1").split("\r\n")
        headers = {}
        for line in lines[1:]:
            name, separator, value = line.partition(":")
            if separator:
                headers[name.strip().lower()] = value.strip()
        key = headers["sec-websocket-key"]
        accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n"
            "\r\n"
        ).encode("ascii")
        self.request.sendall(response)


class VenvPythonLauncherTests(unittest.TestCase):
    def test_accepts_relative_python_symlink_to_sibling_interpreter(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            venv = Path(temporary) / "venv"
            binary_dir = venv / "bin"
            binary_dir.mkdir(parents=True)
            interpreter = binary_dir / "python3.14"
            interpreter.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
            python = binary_dir / "python"
            python.symlink_to("python3.14")

            self.assertEqual(venv_python_executable(venv), python)
            self.assertTrue(python.is_symlink())

    def test_rejects_absolute_python_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            venv = Path(temporary) / "venv"
            binary_dir = venv / "bin"
            binary_dir.mkdir(parents=True)
            python = binary_dir / "python"
            python.symlink_to("/usr/bin/python3")

            with self.assertRaisesRegex(RuntimeError, "relative sibling link"):
                venv_python_executable(venv)

    def test_refuses_missing_virtualenv(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(RuntimeError, "virtualenv is unavailable"):
                venv_python_executable(Path(temporary) / "missing")


class UpgradeBackupTests(unittest.TestCase):
    def test_receipt_uses_explicit_original_backup_hashes_not_legacy_live_hash(self) -> None:
        original_edge = hashlib.sha256(b"original edge").hexdigest()
        original_unit = hashlib.sha256(b"original unit").hexdigest()
        live_edge = hashlib.sha256(b"live edge").hexdigest()
        receipt = {
            "nginx_before_wss_sha256": live_edge,
            "service_unit_before_wss_sha256": original_unit,
            "original_edge_backup_sha256": original_edge,
            "original_unit_backup_sha256": original_unit,
        }

        self.assertEqual(
            expected_original_backup_hashes(receipt),
            {"edge": original_edge, "unit": original_unit},
        )

    def test_receipt_keeps_original_backup_hashes_separate_from_live_upgrade_hashes(self) -> None:
        original_edge = "original edge snapshot\\n"
        original_unit = "original unit snapshot\\n"
        current_edge = "live edge before repeat upgrade\\n"
        current_unit = "live unit before repeat upgrade\\n"
        after_edge = "live edge after repeat upgrade\\n"
        new_unit = "new systemd unit\\n"
        backup_info = {
            "edge_sha256": hashlib.sha256(original_edge.encode()).hexdigest(),
            "unit_sha256": hashlib.sha256(original_unit.encode()).hexdigest(),
        }
        # Legacy receipt fields were overwritten with current live hashes; the
        # explicit original_* fields must take precedence on the next upgrade.
        before_receipt = {
            "nginx_before_wss_sha256": hashlib.sha256(current_edge.encode()).hexdigest(),
            "service_unit_before_wss_sha256": hashlib.sha256(original_unit.encode()).hexdigest(),
            "original_edge_backup_sha256": backup_info["edge_sha256"],
            "original_unit_backup_sha256": backup_info["unit_sha256"],
        }

        result = deployment_receipt_hash_fields(
            before_receipt, backup_info, current_edge, current_unit, after_edge, new_unit
        )

        self.assertEqual(result["nginx_before_wss_sha256"], backup_info["edge_sha256"])
        self.assertEqual(result["service_unit_before_wss_sha256"], backup_info["unit_sha256"])
        self.assertEqual(result["original_edge_backup_sha256"], backup_info["edge_sha256"])
        self.assertEqual(result["original_unit_backup_sha256"], backup_info["unit_sha256"])
        self.assertEqual(result["nginx_last_upgrade_before_sha256"], hashlib.sha256(current_edge.encode()).hexdigest())
        self.assertEqual(result["service_unit_last_upgrade_before_sha256"], hashlib.sha256(current_unit.encode()).hexdigest())
        self.assertEqual(result["nginx_after_wss_sha256"], hashlib.sha256(after_edge.encode()).hexdigest())
        self.assertEqual(result["service_unit_sha256"], hashlib.sha256(new_unit.encode()).hexdigest())

    def test_repeat_upgrade_preserves_original_backup_pair(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            edge_backup = root / "nginx-before-wss.conf"
            unit_backup = root / "service-before-wss.unit"
            original_edge = "original nginx before first WSS upgrade\\n"
            original_unit = "original service unit before first WSS upgrade\\n"
            current_edge = "live nginx after first WSS upgrade\\n"
            current_unit = "live service unit after first WSS upgrade\\n"
            edge_backup.write_text(original_edge, encoding="utf-8")
            unit_backup.write_text(original_unit, encoding="utf-8")
            os.chmod(edge_backup, 0o600)
            os.chmod(unit_backup, 0o600)
            expected_edge_sha = hashlib.sha256(original_edge.encode()).hexdigest()
            expected_unit_sha = hashlib.sha256(original_unit.encode()).hexdigest()

            result = ensure_upgrade_backups(
                edge_backup,
                unit_backup,
                current_edge,
                current_unit,
                expected_edge_sha=expected_edge_sha,
                expected_unit_sha=expected_unit_sha,
            )

            self.assertFalse(result["created"])
            self.assertEqual(result["edge_sha256"], expected_edge_sha)
            self.assertEqual(result["unit_sha256"], expected_unit_sha)
            self.assertEqual(edge_backup.read_text(encoding="utf-8"), original_edge)
            self.assertEqual(unit_backup.read_text(encoding="utf-8"), original_unit)

    def test_first_upgrade_creates_private_original_backup_pair(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            edge_backup = root / "nginx-before-wss.conf"
            unit_backup = root / "service-before-wss.unit"
            edge = "baseline edge\\n"
            unit = "baseline unit\\n"

            result = ensure_upgrade_backups(edge_backup, unit_backup, edge, unit)

            self.assertTrue(result["created"])
            self.assertEqual(edge_backup.read_text(encoding="utf-8"), edge)
            self.assertEqual(unit_backup.read_text(encoding="utf-8"), unit)
            self.assertEqual(os.stat(edge_backup).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(unit_backup).st_mode & 0o777, 0o600)

    def test_refuses_incomplete_original_backup_pair(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            edge_backup = root / "nginx-before-wss.conf"
            unit_backup = root / "service-before-wss.unit"
            edge_backup.write_text("existing edge\\n", encoding="utf-8")
            os.chmod(edge_backup, 0o600)

            with self.assertRaisesRegex(RuntimeError, "backup pair is incomplete"):
                ensure_upgrade_backups(edge_backup, unit_backup, "new edge", "new unit")
            self.assertFalse(unit_backup.exists())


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

    def test_websocket_upgrade_probe_sends_valid_rfc6455_handshake(self) -> None:
        token = "synthetic-token-" + "x" * 48
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _HandshakeHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = verify_websocket_upgrade(
                "127.0.0.1", server.server_address[1], "/kaggle/ws", token, tls=False
            )
            self.assertEqual(result["status"], 101)
            self.assertTrue(result["accept_verified"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_websocket_server_backend_is_declared_for_both_lab_install_paths(self) -> None:
        root = Path(__file__).resolve().parents[1]
        pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
        installer = (root / "scripts/install_goal_memory_mcp_lab.py").read_text(encoding="utf-8")
        upgrader = (root / "scripts/upgrade_goal_memory_mcp_lab_wss.py").read_text(encoding="utf-8")
        self.assertIn(WS_PROTO_REQUIREMENT, pyproject)
        self.assertIn(WS_PROTO_REQUIREMENT, installer)
        self.assertIn(WS_PROTO_REQUIREMENT, upgrader)
        self.assertIn("uvicorn.protocols.websockets.wsproto_impl", upgrader)


if __name__ == "__main__":
    unittest.main()
