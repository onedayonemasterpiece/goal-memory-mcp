#!/usr/bin/env python3
"""Build a one-shot private Kaggle WSS worker notebook from the host-only token file."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import textwrap

DEFAULT_TOKEN_FILE = Path("/home/dev/.local/share/goal-memory-mcp-lab/state/worker.env")
DEFAULT_OUTPUT_DIR = Path("/home/dev/.local/share/goal-memory-mcp-lab/private-kaggle-wss-worker")
KERNEL_ID = "zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101"
TITLE = "Goal Memory MCP Lab Kaggle WSS Worker 20270101"
WSS_URL = "wss://identity.kenigevents.ru/goal-memory-lab/kaggle/ws"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_token(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise RuntimeError("worker token file is not a regular file")
    if stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise RuntimeError("worker token file must be mode 0600")
    lines = path.read_text(encoding="utf-8").splitlines()
    values = [line.partition("=")[2] for line in lines
              if line.startswith("GOAL_MEMORY_LAB_WORKER_TOKEN=")]
    if len(lines) != 1 or len(values) != 1 or len(values[0]) < 32:
        raise RuntimeError("worker token file has an invalid shape")
    return values[0]


def notebook_source(token: str) -> str:
    return textwrap.dedent(r'''
        import asyncio
        import base64
        import datetime as dt
        import hashlib
        import json
        import os
        import platform
        import sys
        import uuid
        from pathlib import Path

        import aiohttp

        WSS_URL = "__WSS_URL__"
        WORKER_TOKEN = __WORKER_TOKEN_LITERAL__
        EXPECTED_MESSAGES = 3
        MAX_RUNTIME_SECONDS = 3600
        RECEIPT_PATH = Path("/kaggle/working/mcp_to_kaggle_receipt.json")

        def sha256(data):
            return hashlib.sha256(data).hexdigest()

        def utc_now():
            return dt.datetime.now(dt.timezone.utc).isoformat()

        async def run_worker():
            started_at = utc_now()
            run_id = "kaggle-" + uuid.uuid4().hex
            launch_nonce = uuid.uuid4().hex
            runtime_incarnation = uuid.uuid4().hex
            messages = []
            generation = None
            send_lock = asyncio.Lock()

            timeout = aiohttp.ClientTimeout(total=None, connect=15, sock_connect=15)
            async with aiohttp.ClientSession(trust_env=False, timeout=timeout) as session:
                async with session.ws_connect(
                    WSS_URL,
                    headers={"Authorization": "Bearer " + WORKER_TOKEN},
                    heartbeat=30,
                    max_msg_size=16 * 1024,
                    autoping=True,
                    autoclose=True,
                ) as websocket:
                    async def send(frame):
                        async with send_lock:
                            await websocket.send_json(frame)

                    await send({
                        "type": "ATTACH",
                        "protocol_version": 1,
                        "run_id": run_id,
                        "launch_nonce": launch_nonce,
                        "runtime_incarnation": runtime_incarnation,
                    })
                    welcome_message = await asyncio.wait_for(websocket.receive(), timeout=15)
                    if welcome_message.type != aiohttp.WSMsgType.TEXT:
                        raise RuntimeError("welcome_frame_missing")
                    welcome = json.loads(welcome_message.data)
                    if (
                        welcome.get("type") != "WELCOME"
                        or welcome.get("protocol_version") != 1
                        or type(welcome.get("connection_generation")) is not int
                    ):
                        raise RuntimeError("welcome_frame_invalid")
                    generation = welcome["connection_generation"]

                    async def heartbeats():
                        while True:
                            await asyncio.sleep(5)
                            await send({
                                "type": "HEARTBEAT",
                                "protocol_version": 1,
                                "connection_generation": generation,
                            })

                    heartbeat_task = asyncio.create_task(heartbeats())
                    try:
                        async with asyncio.timeout(MAX_RUNTIME_SECONDS):
                            while len(messages) < EXPECTED_MESSAGES:
                                incoming = await asyncio.wait_for(websocket.receive(), timeout=20)
                                if incoming.type == aiohttp.WSMsgType.TEXT:
                                    frame = json.loads(incoming.data)
                                elif incoming.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED):
                                    raise ConnectionError("wss_closed")
                                elif incoming.type == aiohttp.WSMsgType.ERROR:
                                    raise ConnectionError("wss_error")
                                else:
                                    raise ValueError("unexpected_wss_frame")

                                if frame.get("type") == "HEARTBEAT_ACK":
                                    if frame.get("connection_generation") != generation:
                                        raise ValueError("heartbeat_generation_mismatch")
                                    continue

                                expected_fields = {
                                    "type", "protocol_version", "connection_generation",
                                    "message_id", "sequence", "byte_count", "sha256", "payload_b64",
                                }
                                if (
                                    frame.get("type") != "PAYLOAD"
                                    or set(frame) != expected_fields
                                    or frame.get("protocol_version") != 1
                                    or frame.get("connection_generation") != generation
                                ):
                                    raise ValueError("payload_frame_contract_mismatch")

                                payload = base64.b64decode(frame["payload_b64"], validate=True)
                                observed_sha = sha256(payload)
                                sequence_ok = frame["sequence"] == len(messages) + 1
                                valid = (
                                    sequence_ok
                                    and len(payload) == frame["byte_count"]
                                    and observed_sha == frame["sha256"]
                                    and isinstance(frame["message_id"], str)
                                )
                                status = "received" if valid else "rejected"
                                receipt = {
                                    "message_id": frame["message_id"],
                                    "sequence": frame["sequence"],
                                    "byte_count": len(payload),
                                    "sha256": observed_sha,
                                    "payload_b64": base64.b64encode(payload).decode("ascii"),
                                    "status": status,
                                    "received_at": utc_now(),
                                }
                                await send({
                                    "type": "ACK",
                                    "protocol_version": 1,
                                    "connection_generation": generation,
                                    "message_id": frame["message_id"],
                                    "sequence": frame["sequence"],
                                    "byte_count": len(payload),
                                    "sha256": observed_sha,
                                    "status": status,
                                })
                                if not valid:
                                    raise ValueError("payload_validation_failed")
                                messages.append(receipt)
                    finally:
                        heartbeat_task.cancel()
                        await asyncio.gather(heartbeat_task, return_exceptions=True)

                    await websocket.close()

            receipt = {
                "status": "complete",
                "protocol": "goal-memory-lab.kaggle-wss.v1",
                "wss_url": WSS_URL,
                "run_id": run_id,
                "runtime_incarnation": runtime_incarnation,
                "connection_generation": generation,
                "started_at": started_at,
                "finished_at": utc_now(),
                "environment": {
                    "python": sys.version.split()[0],
                    "platform": platform.platform(),
                    "kernel_run_type": os.environ.get("KAGGLE_KERNEL_RUN_TYPE"),
                    "internet_enabled": True,
                },
                "expected_messages": EXPECTED_MESSAGES,
                "received_messages": messages,
            }
            encoded = json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            receipt["receipt_sha256"] = sha256(encoded)
            RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({
                "event": "kaggle_wss_receipt_written",
                "path": str(RECEIPT_PATH),
                "message_count": len(messages),
                "message_sha256": [item["sha256"] for item in messages],
                "receipt_sha256": receipt["receipt_sha256"],
            }, ensure_ascii=False))
            return receipt

        try:
            await run_worker()
        except Exception as error:
            failure = {
                "status": "failed",
                "error_type": type(error).__name__,
                "finished_at": utc_now(),
            }
            RECEIPT_PATH.write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"event": "kaggle_wss_worker_failed", **failure}))
            raise
    ''').replace("__WSS_URL__", WSS_URL).replace("__WORKER_TOKEN_LITERAL__", repr(token))


def build(token_file: Path, output_dir: Path) -> dict:
    token = read_token(token_file)
    output_dir = output_dir.expanduser()
    if output_dir.exists() and (output_dir.is_symlink() or not output_dir.is_dir()):
        raise RuntimeError("private output path is not a regular directory")
    output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(output_dir, 0o700)
    allowed = {"kernel-metadata.json", "worker.ipynb"}
    unexpected = {p.name for p in output_dir.iterdir()} - allowed
    if unexpected:
        raise RuntimeError("private output folder contains unexpected files")

    source = notebook_source(token)
    notebook = {
        "cells": [{
            "cell_type": "code",
            "id": "gmlab-wss-worker",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": source.splitlines(keepends=True),
        }],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    metadata = {
        "id": KERNEL_ID,
        "title": TITLE,
        "code_file": "worker.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "false",
        "enable_tpu": "false",
        "enable_internet": "true",
        "machine_shape": "",
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }

    notebook_path = output_dir / "worker.ipynb"
    metadata_path = output_dir / "kernel-metadata.json"
    notebook_bytes = (json.dumps(notebook, ensure_ascii=False, indent=2) + "\n").encode()
    metadata_bytes = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode()
    notebook_path.write_bytes(notebook_bytes)
    metadata_path.write_bytes(metadata_bytes)
    os.chmod(notebook_path, 0o600)
    os.chmod(metadata_path, 0o600)
    return {
        "status": "built_private_kernel_source",
        "kernel_id": KERNEL_ID,
        "output_dir": str(output_dir),
        "notebook_sha256": sha256(notebook_bytes),
        "metadata_sha256": sha256(metadata_bytes),
        "worker_token_embedded_in_private_notebook_source": True,
        "worker_token_disclosed": False,
        "enable_internet": True,
        "is_private": True,
        "runtime_timeout_seconds": 3600,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--token-file", type=Path, default=DEFAULT_TOKEN_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    print(json.dumps(build(args.token_file, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
