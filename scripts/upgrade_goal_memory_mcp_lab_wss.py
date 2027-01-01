#!/usr/bin/env python3
"""Safely add the isolated Kaggle WSS worker route to an existing Lab install."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import stat
import sys

try:
    from scripts.install_goal_memory_mcp_lab import (
        APP, EDGE, EDGE_CONTAINER, HEALTH_URL, HOME, LOCAL_HEALTH_URL,
        PORT, PREFIX, RELEASES, STATE, UNIT, VENV, digest, health, run, service_unit,
        user_bus_environment, write_same_inode,
    )
except ModuleNotFoundError:
    from install_goal_memory_mcp_lab import (
        APP, EDGE, EDGE_CONTAINER, HEALTH_URL, HOME, LOCAL_HEALTH_URL,
        PORT, PREFIX, RELEASES, STATE, UNIT, VENV, digest, health, run, service_unit,
        user_bus_environment, write_same_inode,
    )

HOST = "identity.kenigevents.ru"
WS_PROTO_REQUIREMENT = "wsproto>=1.2,<2"
WORKER_ENV = STATE / "worker.env"
RECEIPT = STATE / "deployment.json"
WSS_MARKER = "# Goal Memory MCP Lab: authenticated Kaggle WSS worker."
WSS_ROUTE = f'''        {WSS_MARKER}
        location = {PREFIX}kaggle/ws {{
            proxy_pass http://127.0.0.1:{PORT}/kaggle/ws;
            include /etc/nginx/proxy-common.conf;
            client_max_body_size 16k;
        }}

'''


def render_wss_edge(original: str) -> str:
    if WSS_MARKER in original:
        if WSS_ROUTE not in original:
            raise RuntimeError("Existing WSS marker differs; refusing edge overwrite")
        return original
    anchor = original.find(f"        location ^~ {PREFIX} {{")
    if anchor < 0:
        raise RuntimeError("Existing exact Lab HTTP route not found")
    return original[:anchor] + WSS_ROUTE + original[anchor:]


def read_or_create_worker_token() -> tuple[str, bool]:
    if WORKER_ENV.exists() or WORKER_ENV.is_symlink():
        if WORKER_ENV.is_symlink() or not WORKER_ENV.is_file():
            raise RuntimeError("Worker token path is not a regular file")
        if stat.S_IMODE(WORKER_ENV.stat().st_mode) & 0o077:
            raise RuntimeError("Worker token file permissions must be 0600")
        lines = WORKER_ENV.read_text(encoding="utf-8").splitlines()
        values = [line.partition("=")[2] for line in lines
                  if line.startswith("GOAL_MEMORY_LAB_WORKER_TOKEN=")]
        if len(values) != 1 or len(values[0]) < 32 or len(lines) != 1:
            raise RuntimeError("Worker token file has an invalid shape")
        return values[0], False
    token = secrets.token_urlsafe(48)
    fd = os.open(WORKER_ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(f"GOAL_MEMORY_LAB_WORKER_TOKEN={token}\n")
        handle.flush()
        os.fsync(handle.fileno())
    return token, True


def write_unit(text: str) -> None:
    if UNIT.is_symlink() or not UNIT.is_file():
        raise RuntimeError("Expected existing Lab user service unit")
    write_same_inode(UNIT, text)
    os.chmod(UNIT, 0o600)


def expected_original_backup_hashes(before_receipt: dict[str, Any]) -> dict[str, str | None]:
    """Prefer immutable backup hashes over legacy fields that may contain live hashes."""
    return {
        "edge": before_receipt.get("original_edge_backup_sha256") or before_receipt.get("nginx_before_wss_sha256"),
        "unit": before_receipt.get("original_unit_backup_sha256") or before_receipt.get("service_unit_before_wss_sha256"),
    }


def deployment_receipt_hash_fields(
    before_receipt: dict[str, Any],
    backup_info: dict[str, Any],
    before_edge: str,
    before_unit: str,
    after_edge: str,
    new_unit: str,
) -> dict[str, str]:
    """Keep immutable original rollback hashes separate from this upgrade's live hashes."""
    original = expected_original_backup_hashes(before_receipt)
    return {
        "nginx_before_wss_sha256": original["edge"] or backup_info["edge_sha256"],
        "nginx_last_upgrade_before_sha256": digest(before_edge),
        "nginx_after_wss_sha256": digest(after_edge),
        "nginx_after_sha256": digest(after_edge),
        "service_unit_before_wss_sha256": original["unit"] or backup_info["unit_sha256"],
        "service_unit_last_upgrade_before_sha256": digest(before_unit),
        "service_unit_sha256": digest(new_unit),
        "original_edge_backup_sha256": backup_info["edge_sha256"],
        "original_unit_backup_sha256": backup_info["unit_sha256"],
    }


def ensure_upgrade_backups(
    edge_backup: Path,
    unit_backup: Path,
    before_edge: str,
    before_unit: str,
    *,
    expected_edge_sha: str | None = None,
    expected_unit_sha: str | None = None,
) -> dict[str, Any]:
    """Create the original rollback pair once, then preserve it across upgrades.

    The backups represent the configuration before the first WSS upgrade. They
    intentionally do not equal the live configuration on a later repeat upgrade.
    Current live files are guarded independently by the deployment receipt.
    """
    edge_present = edge_backup.exists() or edge_backup.is_symlink()
    unit_present = unit_backup.exists() or unit_backup.is_symlink()

    if edge_present or unit_present:
        if not edge_present or not unit_present:
            raise RuntimeError("Existing WSS upgrade backup pair is incomplete")
        for path in (edge_backup, unit_backup):
            if path.is_symlink() or not path.is_file():
                raise RuntimeError(f"Existing WSS upgrade backup is not a regular file: {path.name}")
            if stat.S_IMODE(path.stat().st_mode) & 0o077:
                raise RuntimeError(f"Existing WSS upgrade backup permissions are not private: {path.name}")

        edge_sha = hashlib.sha256(edge_backup.read_bytes()).hexdigest()
        unit_sha = hashlib.sha256(unit_backup.read_bytes()).hexdigest()
        if expected_edge_sha and edge_sha != expected_edge_sha:
            raise RuntimeError("Original Nginx backup differs from its deployment receipt")
        if expected_unit_sha and unit_sha != expected_unit_sha:
            raise RuntimeError("Original service-unit backup differs from its deployment receipt")
        return {
            "created": False,
            "edge_sha256": edge_sha,
            "unit_sha256": unit_sha,
        }

    created: list[Path] = []
    try:
        for path, content in (
            (edge_backup, before_edge),
            (unit_backup, before_unit),
        ):
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            created.append(path)
        return {
            "created": True,
            "edge_sha256": hashlib.sha256(edge_backup.read_bytes()).hexdigest(),
            "unit_sha256": hashlib.sha256(unit_backup.read_bytes()).hexdigest(),
        }
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise


def venv_python_executable(venv: Path) -> Path:
    python = venv / "bin/python"
    if venv.is_symlink() or not venv.is_dir() or not python.exists() or not python.is_file():
        raise RuntimeError("Existing Lab virtualenv is unavailable")
    if python.parent.resolve() != (venv / "bin").resolve():
        raise RuntimeError("Lab virtualenv Python launcher is outside its bin directory")
    if python.is_symlink():
        target = os.readlink(python)
        if os.path.isabs(target) or Path(target).name != target:
            raise RuntimeError("Lab virtualenv Python launcher is not a relative sibling link")
    return python


def ensure_websocket_backend() -> str:
    python = venv_python_executable(VENV)
    prefix_info = run([
        str(python), "-c", "import sys; print(sys.prefix); print(sys.base_prefix)",
    ], timeout=30).splitlines()
    if (
        len(prefix_info) != 2
        or Path(prefix_info[0]).resolve() != VENV.resolve()
        or Path(prefix_info[1]).resolve() == VENV.resolve()
    ):
        raise RuntimeError("Lab Python launcher does not resolve to the existing virtualenv")
    run([
        str(python), "-m", "pip", "install", "--disable-pip-version-check",
        "--no-cache-dir", WS_PROTO_REQUIREMENT,
    ], timeout=180)
    version = run([
        str(python), "-c",
        "import importlib.metadata as m, wsproto, uvicorn.protocols.websockets.wsproto_impl; "
        "print(m.version('wsproto'))",
    ], timeout=30).strip()
    if not re.fullmatch(r"1\.\d+(?:\.\d+)?", version):
        raise RuntimeError(f"Unsupported wsproto version after install: {version!r}")
    return version


def verify_websocket_upgrade(host: str, port: int, path: str, token: str, *, tls: bool) -> dict:
    raw = socket.create_connection((host, port), timeout=10)
    connection = raw
    try:
        if tls:
            connection = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        host_header = host if port in (80, 443) else f"{host}:{port}"
        request = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            f"Authorization: Bearer {token}\r\n"
            "\r\n"
        ).encode("ascii")
        connection.settimeout(10)
        connection.sendall(request)
        response = bytearray()
        while b"\r\n\r\n" not in response:
            chunk = connection.recv(4096)
            if not chunk:
                break
            response.extend(chunk)
            if len(response) > 16384:
                raise RuntimeError("WebSocket upgrade response headers exceeded 16 KiB")
        header_bytes = bytes(response).split(b"\r\n\r\n", 1)[0]
        lines = header_bytes.decode("latin-1", errors="replace").split("\r\n")
        status_line = lines[0] if lines else "empty response"
        parts = status_line.split(" ", 2)
        status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        headers = {}
        for line in lines[1:]:
            name, separator, value = line.partition(":")
            if separator:
                headers[name.strip().lower()] = value.strip()
        expected_accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if status != 101:
            raise RuntimeError(f"WebSocket upgrade failed for {host}{path}: {status_line}")
        if headers.get("sec-websocket-accept") != expected_accept:
            raise RuntimeError(f"WebSocket upgrade accept digest mismatch for {host}{path}")
        return {"status": 101, "accept_verified": True, "host": host, "path": path}
    finally:
        try:
            connection.close()
        finally:
            if connection is not raw:
                raw.close()


def upgrade(repo: Path, expected_sha: str) -> dict:
    if os.getuid() != __import__("pwd").getpwnam("dev").pw_uid:
        raise RuntimeError("Run as the dev user")
    if not APP.is_dir() or APP.is_symlink() or not STATE.is_dir() or STATE.is_symlink():
        raise RuntimeError("Existing Lab application/state directories are unavailable")
    if not RECEIPT.is_file() or RECEIPT.is_symlink():
        raise RuntimeError("Existing Lab deployment receipt is required")
    if not EDGE.is_file() or EDGE.is_symlink() or not UNIT.is_file() or UNIT.is_symlink():
        raise RuntimeError("Expected Lab edge config/service unit is unavailable")
    if run(["systemctl", "--user", "is-active", UNIT.name]).strip() != "active":
        raise RuntimeError("Existing Lab service is not active; refusing upgrade")

    repo = repo.resolve(strict=True)
    source_sha = run(["git", "-C", str(repo), "rev-parse", "HEAD"]).strip()
    if source_sha != expected_sha:
        raise RuntimeError(f"Source SHA mismatch: expected {expected_sha}, got {source_sha}")
    if run(["git", "-C", str(repo), "status", "--porcelain"]).strip():
        raise RuntimeError("Upgrade only from a clean, committed source tree")
    tracking_main = run(["git", "-C", str(repo), "rev-parse", "refs/remotes/origin/main"]).strip()
    if tracking_main != expected_sha:
        raise RuntimeError("Upgrade source must exactly equal fetched origin/main")

    package = repo / "src/goal_memory_mcp"
    init_source = package / "__init__.py"
    server_source = package / "lab_server.py"
    if not init_source.is_file() or not server_source.is_file():
        raise RuntimeError("Isolated Lab package is incomplete")

    before_edge = EDGE.read_text(encoding="utf-8")
    before_receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    if before_receipt.get("service") != UNIT.name or before_receipt.get("bind") != f"127.0.0.1:{PORT}":
        raise RuntimeError("Existing deployment receipt does not identify this Lab service")
    if digest(before_edge) != before_receipt.get("nginx_after_sha256"):
        raise RuntimeError("Live Nginx config drifted since the last Lab deployment")
    after_edge = render_wss_edge(before_edge)

    before_unit = UNIT.read_text(encoding="utf-8")
    if "goal_memory_mcp.lab_server" not in before_unit or f"GOAL_MEMORY_LAB_PORT={PORT}" not in before_unit:
        raise RuntimeError("Existing unit is not the expected Goal Memory MCP Lab unit")
    if before_receipt.get("service_unit_sha256") and digest(before_unit) != before_receipt["service_unit_sha256"]:
        raise RuntimeError("Live Lab service unit drifted since the last deployment")

    release = RELEASES / source_sha
    target = release / "src/goal_memory_mcp"
    if release.exists():
        if release.is_symlink() or not release.is_dir():
            raise RuntimeError("Release path is not a regular directory")
        for source, copied in (
            (init_source, target / "__init__.py"),
            (server_source, target / "lab_server.py"),
        ):
            if not copied.is_file() or digest(copied.read_text(encoding="utf-8")) != digest(
                source.read_text(encoding="utf-8")
            ):
                raise RuntimeError(f"Existing release source mismatch: {copied}")
    else:
        release.mkdir(mode=0o700)
        target.mkdir(parents=True, mode=0o700)
        shutil.copy2(init_source, target / "__init__.py")
        shutil.copy2(server_source, target / "lab_server.py")

    new_unit = service_unit(release, source_sha)
    anchor = f"Environment=GOAL_MEMORY_LAB_PORT={PORT}\n"
    if anchor not in new_unit:
        raise RuntimeError("Lab service unit renderer changed unexpectedly")
    new_unit = new_unit.replace(anchor, anchor + f"EnvironmentFile={WORKER_ENV}\n", 1)

    edge_backup = STATE / "nginx-before-wss.conf"
    unit_backup = STATE / "service-before-wss.unit"
    backup_info = ensure_upgrade_backups(
        edge_backup,
        unit_backup,
        before_edge,
        before_unit,
        expected_edge_sha=expected_original_backup_hashes(before_receipt)["edge"],
        expected_unit_sha=expected_original_backup_hashes(before_receipt)["unit"],
    )
    token, token_created = read_or_create_worker_token()

    unit_changed = False
    edge_changed = False
    try:
        wsproto_version = ensure_websocket_backend()
        write_unit(new_unit)
        unit_changed = True
        run(["systemctl", "--user", "daemon-reload"])
        run(["systemctl", "--user", "restart", UNIT.name], timeout=60)
        local = health(LOCAL_HEALTH_URL)
        local_wss = verify_websocket_upgrade(
            "127.0.0.1", PORT, "/kaggle/ws", token, tls=False
        )
        if EDGE.read_text(encoding="utf-8") != before_edge:
            raise RuntimeError("Nginx config changed concurrently; refusing overwrite")
        write_same_inode(EDGE, after_edge)
        edge_changed = True
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
        public = health(HEALTH_URL)
        public_wss = verify_websocket_upgrade(
            HOST, 443, f"{PREFIX}kaggle/ws", token, tls=True
        )

        updated = dict(before_receipt)
        updated.update({
            "status": "deployed",
            "source_sha": source_sha,
            "bind": f"127.0.0.1:{PORT}",
            "transport": "MCP Streamable HTTP + authenticated outbound Kaggle WSS",
            "public_mcp_url": f"https://{HOST}{PREFIX}mcp",
            "worker_wss_url": f"wss://{HOST}{PREFIX}kaggle/ws",
            "worker_authentication": "one-time bearer token via mode-0600 systemd EnvironmentFile",
            "worker_env_file": str(WORKER_ENV),
            "worker_env_sha256": digest(WORKER_ENV.read_text(encoding="utf-8")),
            "worker_token_created_by_this_upgrade": token_created,
            **deployment_receipt_hash_fields(
                before_receipt, backup_info, before_edge, before_unit, after_edge, new_unit
            ),
            "wsproto_version": wsproto_version,
            "local_wss_handshake": local_wss,
            "public_wss_handshake": public_wss,
            "kaggle_or_worker_channel": True,
            "tools": ["lab_info", "ping", "echo", "send_payload"],
            "local_health": local,
            "public_health": public,
            "original_backup_pair_created": backup_info["created"],
            "wss_route": f"{PREFIX}kaggle/ws",
            "payload_storage": "memory_only",
        })
        RECEIPT.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
        os.chmod(RECEIPT, 0o600)
        result = {
            "status": "upgraded",
            "source_sha": source_sha,
            "service": UNIT.name,
            "bind": f"127.0.0.1:{PORT}",
            "public_health": public,
            "public_mcp_url": updated["public_mcp_url"],
            "worker_wss_url": updated["worker_wss_url"],
            "worker_env_file": str(WORKER_ENV),
            "worker_env_sha256": updated["worker_env_sha256"],
            "nginx_before_wss_sha256": updated["nginx_before_wss_sha256"],
            "nginx_after_wss_sha256": updated["nginx_after_wss_sha256"],
            "service_unit_sha256": updated["service_unit_sha256"],
            "original_backup_pair_created": backup_info["created"],
            "original_edge_backup_sha256": backup_info["edge_sha256"],
            "original_unit_backup_sha256": backup_info["unit_sha256"],
            "wsproto_version": wsproto_version,
            "local_wss_handshake": local_wss,
            "public_wss_handshake": public_wss,
            "tools": updated["tools"],
            "kaggle_or_worker_channel": True,
            "token_value_disclosed": False,
        }
        print(json.dumps(result, indent=2))
        return result
    except BaseException:
        if edge_changed:
            write_same_inode(EDGE, before_edge)
            run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
            run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
        if unit_changed:
            write_unit(before_unit)
            run(["systemctl", "--user", "daemon-reload"])
            run(["systemctl", "--user", "restart", UNIT.name], timeout=60)
        if token_created:
            WORKER_ENV.unlink(missing_ok=True)
        raise


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--expected-sha", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.expected_sha):
        parser.error("--expected-sha must be a full lowercase Git SHA")
    upgrade(args.repo, args.expected_sha)


if __name__ == "__main__":
    main()
