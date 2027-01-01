#!/usr/bin/env python3
"""Install or roll back the isolated Goal Memory MCP Lab on the owner HTTPS edge."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pwd
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

HOST = "identity.kenigevents.ru"
PORT = 7321
PREFIX = "/goal-memory-lab/"
MCP_URL = f"https://{HOST}{PREFIX}mcp"
HEALTH_URL = f"https://{HOST}{PREFIX}healthz"
LOCAL_HEALTH_URL = f"http://127.0.0.1:{PORT}/healthz"
HOME = Path("/home/dev")
APP = HOME / ".local/share/goal-memory-mcp-lab"
RELEASES = APP / "releases"
STATE = APP / "state"
VENV = APP / "venv"
UNIT = HOME / ".config/systemd/user/goal-memory-mcp-lab.service"
EDGE = HOME / ".local/state/my-data-hub-control-plane/edge/nginx.conf"
EDGE_CONTAINER = "record-idea-hub-backend-edge-1"
MARKER = "# Goal Memory MCP Lab: isolated tool surface."
ROUTE = f"""        {MARKER}
        location ^~ {PREFIX} {{
            proxy_pass http://127.0.0.1:{PORT}/;
            include /etc/nginx/proxy-common.conf;
            client_max_body_size 16k;
        }}

"""


def run(args: list[str], timeout: int = 60) -> str:
    result = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(
            f"{Path(args[0]).name} failed ({result.returncode}): "
            f"{result.stderr[-1600:]}"
        )
    return result.stdout


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_same_inode(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())


def render_edge(original: str) -> str:
    if MARKER in original:
        if ROUTE not in original:
            raise RuntimeError("Existing lab route marker differs; refusing replacement")
        return original
    start = original.index(f"        server_name {HOST};")
    next_server = original.find("\n    server {", start + 1)
    if next_server < 0:
        next_server = original.rfind("\n}")
    anchor = original.find("\n        location / {", start)
    if anchor < 0 or anchor > next_server:
        raise RuntimeError("Identity HTTPS vhost insertion point not found")
    return original[:anchor] + "\n" + ROUTE + original[anchor:]


def health(url: str, host_header: str | None = None, attempts: int = 12) -> dict:
    last: Exception | None = None
    for _ in range(attempts):
        try:
            headers = {"Host": host_header} if host_header else {}
            with urlopen(Request(url, headers=headers), timeout=4) as response:
                payload = json.loads(response.read(4096).decode("utf-8"))
                if response.status != 200 or payload.get("status") != "ok":
                    raise RuntimeError(f"Unexpected health payload: {payload!r}")
                return payload
        except Exception as exc:
            last = exc
            time.sleep(1)
    raise RuntimeError(f"Health check failed for {url}: {last}")


def service_unit(release: Path, source_sha: str) -> str:
    return f"""[Unit]
Description=Goal Memory MCP Lab (isolated ChatGPT connector test)
After=network.target

[Service]
Type=simple
WorkingDirectory={HOME}
Environment=PYTHONPATH={release / "src"}
Environment=GOAL_MEMORY_LAB_BUILD={source_sha}
Environment=GOAL_MEMORY_LAB_PORT={PORT}
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart={VENV}/bin/python -m goal_memory_mcp.lab_server
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ProtectKernelTunables=true
ProtectControlGroups=true
ProtectKernelModules=true
LockPersonality=true
RestrictSUIDSGID=true
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
UMask=0077
TimeoutStopSec=15

[Install]
WantedBy=default.target
"""


def install(repo: Path, expected_sha: str) -> dict:
    if os.getuid() != pwd.getpwnam("dev").pw_uid:
        raise RuntimeError("Run as the dev user")
    if not EDGE.is_file() or EDGE.is_symlink() or not UNIT.parent.is_dir():
        raise RuntimeError("Expected owner edge config or user unit directory is unavailable")
    if UNIT.exists() or UNIT.is_symlink() or APP.exists() or APP.is_symlink():
        raise RuntimeError("Lab service/app path already exists; refusing overwrite")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", PORT))

    repo = repo.resolve(strict=True)
    source_sha = run(["git", "-C", str(repo), "rev-parse", "HEAD"]).strip()
    if source_sha != expected_sha:
        raise RuntimeError(f"Source SHA mismatch: expected {expected_sha}, got {source_sha}")
    if run(["git", "-C", str(repo), "status", "--porcelain"]).strip():
        raise RuntimeError("Install only from a clean, committed source tree")
    branch = run(["git", "-C", str(repo), "branch", "--show-current"]).strip()
    tracking_main = run(["git", "-C", str(repo), "rev-parse", "refs/remotes/origin/main"]).strip()
    if tracking_main != expected_sha:
        raise RuntimeError("Install only when the exact source SHA equals the fetched origin/main")
    if branch not in {"main", ""} and not branch.startswith("chatgpt/gm0584-deploy-"):
        raise RuntimeError("Install only from canonical main or its clean, exact-SHA deploy worktree")

    package = repo / "src/goal_memory_mcp"
    if not (package / "lab_server.py").is_file() or not (package / "__init__.py").is_file():
        raise RuntimeError("Isolated lab package is incomplete")

    APP.mkdir(mode=0o700)
    RELEASES.mkdir(mode=0o700)
    STATE.mkdir(mode=0o700)
    release = RELEASES / source_sha
    release.mkdir(mode=0o700)
    target = release / "src/goal_memory_mcp"
    target.mkdir(parents=True, mode=0o700)
    shutil.copy2(package / "__init__.py", target / "__init__.py")
    shutil.copy2(package / "lab_server.py", target / "lab_server.py")

    run([sys.executable, "-m", "venv", str(VENV)], timeout=120)
    python = str(VENV / "bin/python")
    run([python, "-m", "pip", "install", "--disable-pip-version-check",
         "--no-cache-dir", "mcp==2.4.1", "uvicorn==0.35.0"], timeout=600)

    fd = os.open(UNIT, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(service_unit(release, source_sha))
        handle.flush()
        os.fsync(handle.fileno())

    before = EDGE.read_text(encoding="utf-8")
    after = render_edge(before)
    (STATE / "nginx-before.conf").write_text(before, encoding="utf-8")
    (STATE / "nginx-candidate.conf").write_text(after, encoding="utf-8")
    service_started = False
    edge_changed = False
    try:
        run(["systemctl", "--user", "daemon-reload"])
        run(["systemctl", "--user", "enable", "--now", UNIT.name])
        service_started = True
        local = health(LOCAL_HEALTH_URL)
        if EDGE.read_text(encoding="utf-8") != before:
            raise RuntimeError("Edge config changed concurrently; refusing overwrite")
        write_same_inode(EDGE, after)
        edge_changed = True
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
        run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
        public = health(HEALTH_URL)
        receipt = {
            "status": "deployed",
            "source_sha": source_sha,
            "service": UNIT.name,
            "bind": f"127.0.0.1:{PORT}",
            "public_mcp_url": MCP_URL,
            "public_health_url": HEALTH_URL,
            "local_health": local,
            "public_health": public,
            "nginx_before_sha256": digest(before),
            "nginx_after_sha256": digest(after),
            "transport": "MCP Streamable HTTP",
            "authentication": "none; diagnostics-only public tool surface",
            "tools": ["lab_info", "ping", "echo"],
            "kaggle_or_worker_channel": False,
        }
        receipt_file = STATE / "deployment.json"
        receipt_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        os.chmod(receipt_file, 0o600)
        print(json.dumps(receipt, indent=2))
        return receipt
    except BaseException:
        if edge_changed:
            write_same_inode(EDGE, before)
            run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
            run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
        if service_started:
            run(["systemctl", "--user", "disable", "--now", UNIT.name])
        UNIT.unlink(missing_ok=True)
        run(["systemctl", "--user", "daemon-reload"])
        raise


def rollback() -> dict:
    if os.getuid() != pwd.getpwnam("dev").pw_uid:
        raise RuntimeError("Run as the dev user")
    receipt_file = STATE / "deployment.json"
    backup_file = STATE / "nginx-before.conf"
    if not receipt_file.is_file() or not backup_file.is_file():
        raise RuntimeError("Deployment receipt or Nginx backup is missing")
    receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
    current = EDGE.read_text(encoding="utf-8")
    backup = backup_file.read_text(encoding="utf-8")
    if digest(current) != receipt["nginx_after_sha256"] or digest(backup) != receipt["nginx_before_sha256"]:
        raise RuntimeError("Edge or backup digest changed; refusing rollback")
    write_same_inode(EDGE, backup)
    run(["docker", "exec", EDGE_CONTAINER, "nginx", "-t"])
    run(["docker", "exec", EDGE_CONTAINER, "nginx", "-s", "reload"])
    run(["systemctl", "--user", "disable", "--now", UNIT.name])
    UNIT.unlink(missing_ok=True)
    run(["systemctl", "--user", "daemon-reload"])
    result = {"status": "rolled_back", "edge_sha256": digest(backup)}
    print(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--expected-sha")
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    if args.rollback:
        rollback()
        return
    if not args.expected_sha or len(args.expected_sha) != 40 or any(
        c not in "0123456789abcdef" for c in args.expected_sha
    ):
        parser.error("--expected-sha must be a full lowercase Git SHA")
    install(args.repo, args.expected_sha)


if __name__ == "__main__":
    main()
