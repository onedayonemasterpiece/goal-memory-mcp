#!/usr/bin/env python3
"""Safely add the isolated Kaggle WSS worker route to an existing Lab install."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys

try:
    from scripts.install_goal_memory_mcp_lab import (
        APP, EDGE, EDGE_CONTAINER, HEALTH_URL, HOME, LOCAL_HEALTH_URL,
        PORT, PREFIX, RELEASES, STATE, UNIT, digest, health, run, service_unit,
        user_bus_environment, write_same_inode,
    )
except ModuleNotFoundError:
    from install_goal_memory_mcp_lab import (
        APP, EDGE, EDGE_CONTAINER, HEALTH_URL, HOME, LOCAL_HEALTH_URL,
        PORT, PREFIX, RELEASES, STATE, UNIT, digest, health, run, service_unit,
        user_bus_environment, write_same_inode,
    )

HOST = "identity.kenigevents.ru"
WORKER_ENV = STATE / "worker.env"
RECEIPT = STATE / "deployment.json"
WSS_MARKER = "# Goal Memory MCP Lab: authenticated Kaggle WSS worker."
WSS_ROUTE = f'''        {WSS_MARKER}
        location = {PREFIX}kaggle/ws {{
            proxy_pass http://127.0.0.1:{PORT}/kaggle/ws;
            include /etc/nginx/proxy-common.conf;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_read_timeout 30s;
            proxy_send_timeout 30s;
            proxy_buffering off;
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

    token, token_created = read_or_create_worker_token()
    del token  # Never place the secret in a receipt, log line, or command output.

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
    if edge_backup.exists() or unit_backup.exists():
        if not edge_backup.is_file() or edge_backup.is_symlink() or not unit_backup.is_file() or unit_backup.is_symlink():
            raise RuntimeError("Existing WSS upgrade backup paths are invalid")
        if edge_backup.read_text(encoding="utf-8") != before_edge or unit_backup.read_text(encoding="utf-8") != before_unit:
            raise RuntimeError("Existing WSS upgrade backups differ; refusing to overwrite")
    else:
        edge_backup.write_text(before_edge, encoding="utf-8")
        unit_backup.write_text(before_unit, encoding="utf-8")
        os.chmod(edge_backup, 0o600)
        os.chmod(unit_backup, 0o600)

    unit_changed = False
    edge_changed = False
    try:
        write_unit(new_unit)
        unit_changed = True
        run(["systemctl", "--user", "daemon-reload"])
        run(["systemctl", "--user", "restart", UNIT.name], timeout=60)
        local = health(LOCAL_HEALTH_URL)
        if EDGE.read_text(encoding="utf-8") != before_edge:
            raise RuntimeError("Nginx config changed concurrently; refusing overwrite")
        write_same_inode(EDGE, after_edge)
        edge_changed = True
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
        public = health(HEALTH_URL)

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
            "kaggle_or_worker_channel": True,
            "tools": ["lab_info", "ping", "echo", "send_payload"],
            "local_health": local,
            "public_health": public,
            "nginx_before_wss_sha256": digest(before_edge),
            "nginx_after_wss_sha256": digest(after_edge),
            "nginx_after_sha256": digest(after_edge),
            "service_unit_sha256": digest(new_unit),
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
