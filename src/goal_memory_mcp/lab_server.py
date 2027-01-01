"""Isolated MCP connector lab with one authenticated Kaggle WSS worker."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

_SERVER_NAME = "Goal Memory MCP Lab"
_BUILD_SHA = os.environ.get("GOAL_MEMORY_LAB_BUILD", "unversioned")
_MAX_BODY_BYTES = 16 * 1024
_MAX_REQUESTS_PER_MINUTE = 90
_MAX_PAYLOAD_BYTES = 8 * 1024
_MAX_PENDING = 4
_MAX_RECENT = 8
_MAX_FRAGMENT_CHARS = 88
_ASSEMBLY_TTL_SECONDS = 120
_ACK_TIMEOUT_SECONDS = 12
_HEARTBEAT_TIMEOUT_SECONDS = 18
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,24}$")
_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_B64_RE = re.compile(r"^[A-Za-z0-9+/]*={0,2}$")
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")

mcp = MCPServer(
    name="goal-memory-mcp-lab",
    title=_SERVER_NAME,
    version="0.2.0",
    instructions=(
        "Isolated test connector only. It can report metadata, echo bounded text, "
        "and deliver explicitly addressed test payloads to one authenticated Kaggle "
        "WSS worker. No Goal Memory production data, PostgreSQL, or RKB adapter is connected."
    ),
    log_level="WARNING",
)


class WorkerDisconnected(RuntimeError):
    pass


class AckMismatch(RuntimeError):
    pass


@dataclass
class WorkerSession:
    websocket: WebSocket
    generation: int
    run_id: str
    launch_nonce: str
    runtime_incarnation: str
    last_heartbeat: float = field(default_factory=time.monotonic)
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class WorkerChannel:
    """One authenticated, bounded, in-memory Kaggle worker attachment."""

    def __init__(self) -> None:
        self.session: WorkerSession | None = None
        self.generation = 0
        self.pending: dict[str, dict[str, Any]] = {}
        self.last_sequence = 0
        self.runtime_incarnation: str | None = None
        self.uncertain: dict[str, Any] | None = None
        self.recent: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self.assembly: dict[str, Any] | None = None

    def info(self) -> dict[str, Any]:
        session = self.session
        connected = bool(
            session is not None
            and time.monotonic() - session.last_heartbeat < _HEARTBEAT_TIMEOUT_SECONDS
        )
        return {
            "connected": connected,
            "connection_generation": session.generation if connected and session else None,
            "pending_acknowledgements": len(self.pending),
            "last_sequence": self.last_sequence,
            "max_pending_acknowledgements": _MAX_PENDING,
            "max_payload_bytes": _MAX_PAYLOAD_BYTES,
            "delivery_unknown": self.uncertain is not None,
        }

    async def serve(self, websocket: WebSocket) -> None:
        expected_token = os.environ.get("GOAL_MEMORY_LAB_WORKER_TOKEN", "")
        supplied = websocket.headers.get("authorization", "")
        if len(expected_token) < 32 or not supplied.startswith("Bearer "):
            await websocket.close(code=4403)
            return
        if not hmac.compare_digest(supplied[7:], expected_token):
            await websocket.close(code=4403)
            return

        await websocket.accept()
        session: WorkerSession | None = None
        try:
            hello = await asyncio.wait_for(websocket.receive_json(), timeout=10)
            required = {
                "type", "protocol_version", "run_id", "launch_nonce", "runtime_incarnation"
            }
            if (
                type(hello) is not dict
                or set(hello) != required
                or hello.get("type") != "ATTACH"
                or type(hello.get("protocol_version")) is not int
                or hello["protocol_version"] != 1
                or any(
                    not isinstance(hello.get(key), str)
                    or not _IDENTIFIER_RE.fullmatch(hello[key])
                    for key in ("run_id", "launch_nonce", "runtime_incarnation")
                )
            ):
                await websocket.close(code=4400)
                return

            existing = self.session
            if existing is not None:
                if time.monotonic() - existing.last_heartbeat < _HEARTBEAT_TIMEOUT_SECONDS:
                    await websocket.close(code=4409)
                    return
                try:
                    await existing.websocket.close(code=4408)
                except Exception:
                    pass

            # A fresh Kaggle runtime starts its own message sequence at one.
            # Keep recent-ID dedupe and ambiguous-delivery state across incarnations.
            if hello["runtime_incarnation"] != self.runtime_incarnation:
                self.runtime_incarnation = hello["runtime_incarnation"]
                self.last_sequence = 0
                self.assembly = None

            self.generation += 1
            session = WorkerSession(
                websocket=websocket,
                generation=self.generation,
                run_id=hello["run_id"],
                launch_nonce=hello["launch_nonce"],
                runtime_incarnation=hello["runtime_incarnation"],
            )
            self.session = session
            await websocket.send_json({
                "type": "WELCOME",
                "protocol_version": 1,
                "connection_generation": session.generation,
                "heartbeat_interval_seconds": 5,
                "max_payload_bytes": _MAX_PAYLOAD_BYTES,
            })

            while True:
                raw = await asyncio.wait_for(
                    websocket.receive_text(), timeout=_HEARTBEAT_TIMEOUT_SECONDS
                )
                try:
                    frame = json.loads(raw)
                except (TypeError, ValueError):
                    await websocket.close(code=4400)
                    return
                if (
                    type(frame) is not dict
                    or type(frame.get("protocol_version")) is not int
                    or frame["protocol_version"] != 1
                    or type(frame.get("connection_generation")) is not int
                    or frame["connection_generation"] != session.generation
                ):
                    await websocket.close(code=4400)
                    return

                if frame.get("type") == "HEARTBEAT":
                    if set(frame) != {"type", "protocol_version", "connection_generation"}:
                        await websocket.close(code=4400)
                        return
                    session.last_heartbeat = time.monotonic()
                    await websocket.send_json({
                        "type": "HEARTBEAT_ACK",
                        "protocol_version": 1,
                        "connection_generation": session.generation,
                    })
                    continue

                if frame.get("type") != "ACK":
                    await websocket.close(code=4400)
                    return
                ack_fields = {
                    "type", "protocol_version", "connection_generation",
                    "message_id", "sequence", "byte_count", "sha256", "status",
                }
                if set(frame) != ack_fields:
                    await websocket.close(code=4400)
                    return
                message_id = frame.get("message_id")
                pending = self.pending.get(message_id) if isinstance(message_id, str) else None
                if pending is None:
                    # An ACK without a live, matching MCP caller is never accepted.
                    await websocket.close(code=4400)
                    return
                expected = pending["expected"]
                observed = {
                    "connection_generation": frame["connection_generation"],
                    "message_id": message_id,
                    "sequence": frame.get("sequence"),
                    "byte_count": frame.get("byte_count"),
                    "sha256": frame.get("sha256"),
                    "status": frame.get("status"),
                }
                if any(observed[key] != expected[key] for key in expected):
                    if not pending["future"].done():
                        pending["future"].set_exception(AckMismatch("ack_mismatch"))
                    continue
                if not pending["future"].done():
                    pending["future"].set_result(observed)

        except (asyncio.TimeoutError, WebSocketDisconnect):
            try:
                await websocket.close(code=4408)
            except Exception:
                pass
        except asyncio.CancelledError:
            raise
        except Exception:
            try:
                await websocket.close(code=1011)
            except Exception:
                pass
        finally:
            if session is not None and self.session is session:
                self.session = None
                for pending in tuple(self.pending.values()):
                    if pending["expected"]["connection_generation"] == session.generation:
                        future = pending["future"]
                        if not future.done():
                            future.set_exception(WorkerDisconnected("worker_disconnected"))

    async def send_payload(self, message_id: str, sequence: int, payload: bytes) -> dict[str, Any]:
        if not _ID_RE.fullmatch(message_id):
            raise ValueError("invalid_message_id")
        if type(sequence) is not int or sequence < 1:
            raise ValueError("invalid_sequence")
        if not isinstance(payload, bytes) or not 1 <= len(payload) <= _MAX_PAYLOAD_BYTES:
            raise ValueError("payload_size")

        digest = hashlib.sha256(payload).hexdigest()
        prior = self.recent.get(message_id)
        if prior is not None:
            if (
                prior["sequence"] != sequence
                or prior["sha256"] != digest
                or prior["byte_count"] != len(payload)
            ):
                raise ValueError("message_id_reuse_mismatch")
            return {**prior, "status": "already_delivered", "duplicate": True}
        if self.uncertain is not None:
            raise WorkerDisconnected("prior_delivery_outcome_unknown")
        if sequence != self.last_sequence + 1:
            raise ValueError("out_of_order_sequence")

        session = self.session
        if (
            session is None
            or time.monotonic() - session.last_heartbeat >= _HEARTBEAT_TIMEOUT_SECONDS
        ):
            raise WorkerDisconnected("kaggle_worker_not_connected")
        if len(self.pending) >= _MAX_PENDING:
            raise RuntimeError("pending_ack_limit")
        if message_id in self.pending:
            raise RuntimeError("message_already_pending")

        expected = {
            "connection_generation": session.generation,
            "message_id": message_id,
            "sequence": sequence,
            "byte_count": len(payload),
            "sha256": digest,
            "status": "received",
        }
        future = asyncio.get_running_loop().create_future()
        self.pending[message_id] = {"expected": expected, "future": future}
        frame = {
            "type": "PAYLOAD",
            "protocol_version": 1,
            "connection_generation": session.generation,
            "message_id": message_id,
            "sequence": sequence,
            "byte_count": len(payload),
            "sha256": digest,
            "payload_b64": base64.b64encode(payload).decode("ascii"),
        }
        send_attempted = False
        try:
            async with session.send_lock:
                if self.session is not session:
                    raise WorkerDisconnected("worker_attachment_changed")
                send_attempted = True
                await session.websocket.send_json(frame)
            ack = await asyncio.wait_for(future, timeout=_ACK_TIMEOUT_SECONDS)
            result = {
                "status": "delivered",
                "message_id": message_id,
                "sequence": sequence,
                "byte_count": len(payload),
                "sha256": digest,
                "connection_generation": session.generation,
                "ack": ack,
                "duplicate": False,
            }
            self.last_sequence = sequence
            self.recent[message_id] = result
            self.recent.move_to_end(message_id)
            while len(self.recent) > _MAX_RECENT:
                self.recent.popitem(last=False)
            return result
        except asyncio.TimeoutError:
            if send_attempted:
                self.uncertain = {
                    "message_id": message_id, "sequence": sequence,
                    "byte_count": len(payload), "sha256": digest,
                }
            raise WorkerDisconnected("delivery_unknown_ack_timeout") from None
        except (AckMismatch, WorkerDisconnected):
            if send_attempted:
                self.uncertain = {
                    "message_id": message_id, "sequence": sequence,
                    "byte_count": len(payload), "sha256": digest,
                }
            raise
        except Exception:
            if send_attempted:
                self.uncertain = {
                    "message_id": message_id, "sequence": sequence,
                    "byte_count": len(payload), "sha256": digest,
                }
            raise WorkerDisconnected("delivery_unknown_transport_error") from None
        finally:
            self.pending.pop(message_id, None)

    async def echo_control(self, message: str) -> dict[str, Any]:
        now = time.monotonic()
        if self.assembly is not None and now > self.assembly["expires_at"]:
            self.assembly = None

        parts = message.split("|")
        if len(parts) < 3 or parts[0] != "G1":
            raise ValueError("invalid_lab_control")
        command = parts[1]

        if command == "O":
            if len(parts) != 6:
                raise ValueError("invalid_open_frame")
            _, _, message_id, sequence_text, bytes_text, digest = parts
            if not _ID_RE.fullmatch(message_id) or not _HEX_RE.fullmatch(digest):
                raise ValueError("invalid_message_identity")
            if not sequence_text.isdigit() or not bytes_text.isdigit():
                raise ValueError("invalid_message_size_or_sequence")
            sequence, byte_count = int(sequence_text), int(bytes_text)

            prior = self.recent.get(message_id)
            if prior is not None:
                if prior["sequence"] != sequence or prior["sha256"] != digest or prior["byte_count"] != byte_count:
                    raise ValueError("message_id_reuse_mismatch")
                return {**prior, "status": "already_delivered", "duplicate": True}
            if self.uncertain is not None:
                raise WorkerDisconnected("prior_delivery_outcome_unknown")
            if self.assembly is not None:
                raise ValueError("another_message_is_open")
            if sequence != self.last_sequence + 1:
                raise ValueError("out_of_order_sequence")
            if not 1 <= byte_count <= _MAX_PAYLOAD_BYTES:
                raise ValueError("payload_size")
            self.assembly = {
                "message_id": message_id,
                "sequence": sequence,
                "byte_count": byte_count,
                "sha256": digest,
                "encoded": [],
                "encoded_length": 0,
                "next_part": 0,
                "expected_encoded_length": ((byte_count + 2) // 3) * 4,
                "expires_at": now + _ASSEMBLY_TTL_SECONDS,
            }
            return {
                "status": "opened", "message_id": message_id,
                "sequence": sequence, "byte_count": byte_count, "next_part": 0,
            }

        if command == "D":
            if len(parts) != 5:
                raise ValueError("invalid_data_frame")
            _, _, message_id, part_text, fragment = parts
            assembly = self.assembly
            if assembly is None or message_id != assembly["message_id"]:
                raise ValueError("no_matching_open_message")
            if not part_text.isdigit() or int(part_text) != assembly["next_part"]:
                raise ValueError("out_of_order_fragment")
            if (
                not fragment or len(fragment) > _MAX_FRAGMENT_CHARS
                or (assembly["encoded_length"] + len(fragment) < assembly["expected_encoded_length"]
                    and len(fragment) % 4 != 0)
                or not _B64_RE.fullmatch(fragment)
            ):
                raise ValueError("invalid_base64_fragment")
            new_length = assembly["encoded_length"] + len(fragment)
            if new_length > assembly["expected_encoded_length"]:
                raise ValueError("encoded_payload_too_large")
            assembly["encoded"].append(fragment)
            assembly["encoded_length"] = new_length
            assembly["next_part"] += 1
            assembly["expires_at"] = now + _ASSEMBLY_TTL_SECONDS
            return {
                "status": "fragment_accepted", "message_id": message_id,
                "next_part": assembly["next_part"], "encoded_bytes": new_length,
            }

        if command == "S":
            if len(parts) != 3:
                raise ValueError("invalid_send_frame")
            message_id = parts[2]
            prior = self.recent.get(message_id)
            if prior is not None:
                return {**prior, "status": "already_delivered", "duplicate": True}
            assembly = self.assembly
            if assembly is None or message_id != assembly["message_id"]:
                raise ValueError("no_matching_open_message")
            encoded = "".join(assembly["encoded"])
            if assembly["encoded_length"] != assembly["expected_encoded_length"]:
                raise ValueError("incomplete_payload")
            try:
                payload = base64.b64decode(encoded, validate=True)
            except (ValueError, base64.binascii.Error):
                self.assembly = None
                raise ValueError("invalid_base64_payload") from None
            if len(payload) != assembly["byte_count"]:
                self.assembly = None
                raise ValueError("payload_byte_count_mismatch")
            digest = hashlib.sha256(payload).hexdigest()
            if digest != assembly["sha256"]:
                self.assembly = None
                raise ValueError("payload_sha256_mismatch")
            self.assembly = None
            return await self.send_payload(
                assembly["message_id"], assembly["sequence"], payload
            )

        raise ValueError("unknown_lab_control")


worker = WorkerChannel()


@mcp.tool()
def lab_info() -> dict[str, Any]:
    """Return static identity and live capabilities for this isolated lab."""
    state = worker.info()
    return {
        "name": _SERVER_NAME,
        "purpose": "ChatGPT MCP control plane with a bounded Kaggle WSS test worker",
        "build_sha": _BUILD_SHA,
        "transport": "MCP Streamable HTTP + authenticated outbound Kaggle WSS",
        "production_goal_memory_connected": False,
        "postgres_connected": False,
        "rkb_connected": False,
        "kaggle_worker_connected": state["connected"],
        "worker_connection_generation": state["connection_generation"],
        "pending_acknowledgements": state["pending_acknowledgements"],
        "last_sequence": state["last_sequence"],
        "tools": ["lab_info", "ping", "echo", "send_payload"],
        "max_payload_bytes": _MAX_PAYLOAD_BYTES,
        "payload_storage": "memory_only",
        "delivery_unknown": state["delivery_unknown"],
    }


@mcp.tool()
def ping(
    nonce: Annotated[
        str,
        Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._:-]+$"),
    ],
) -> dict[str, str]:
    """Return pong with the exact caller nonce and a deterministic digest."""
    digest = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    return {"response": "pong", "nonce": nonce, "nonce_sha256": digest}


@mcp.tool()
async def echo(
    message: Annotated[str, Field(min_length=1, max_length=128)],
) -> dict[str, Any]:
    """Echo short text, or carry one framed fragment to the attached Kaggle WSS worker."""
    encoded = message.encode("utf-8")
    if message.startswith("G1|"):
        return await worker.echo_control(message)
    return {
        "message": message,
        "character_count": len(message),
        "utf8_bytes": len(encoded),
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "persisted": False,
        "forwarded": False,
    }


@mcp.tool()
async def send_payload(
    message_id: Annotated[str, Field(min_length=8, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")],
    sequence: Annotated[int, Field(ge=1, le=1000000)],
    payload_b64: Annotated[str, Field(min_length=4, max_length=11000)],
) -> dict[str, Any]:
    """Send a bounded base64 payload to the one attached Kaggle WSS worker and await its matching ACK."""
    if not _B64_RE.fullmatch(payload_b64):
        raise ValueError("invalid_base64_payload")
    try:
        payload = base64.b64decode(payload_b64, validate=True)
    except (ValueError, base64.binascii.Error):
        raise ValueError("invalid_base64_payload") from None
    return await worker.send_payload(message_id, sequence, payload)


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_: Request) -> JSONResponse:
    return JSONResponse({
        "status": "ok",
        "component": "goal-memory-mcp-lab",
        "build_sha": _BUILD_SHA,
        "kaggle_worker_connected": worker.info()["connected"],
    })


class RequestGuard:
    """Small in-process guard for the public MCP HTTP surface."""

    def __init__(
        self, app: Any, *, max_requests: int = _MAX_REQUESTS_PER_MINUTE,
        window_seconds: float = 60.0, max_body_bytes: int = _MAX_BODY_BYTES,
    ) -> None:
        self.app = app
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_body_bytes = max_body_bytes
        self.requests: deque[float] = deque()

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http" or scope.get("path") not in {"/mcp", "/mcp/"}:
            await self.app(scope, receive, send)
            return
        now = time.monotonic()
        cutoff = now - self.window_seconds
        while self.requests and self.requests[0] <= cutoff:
            self.requests.popleft()
        if len(self.requests) >= self.max_requests:
            response = JSONResponse({"error": "rate_limit_exceeded"}, status_code=429)
            await response(scope, receive, send)
            return
        self.requests.append(now)
        if scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return
        content_length = next(
            (value.decode("latin-1") for name, value in scope.get("headers", [])
             if name.lower() == b"content-length"), None,
        )
        if content_length is not None:
            try:
                if int(content_length) > self.max_body_bytes:
                    response = JSONResponse({"error": "request_too_large"}, status_code=413)
                    await response(scope, receive, send)
                    return
            except ValueError:
                response = JSONResponse({"error": "invalid_content_length"}, status_code=400)
                await response(scope, receive, send)
                return
        buffered: list[dict[str, Any]] = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                buffered.append(message)
                break
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > self.max_body_bytes:
                    response = JSONResponse({"error": "request_too_large"}, status_code=413)
                    await response(scope, receive, send)
                    return
                buffered.append(message)
                if not message.get("more_body", False):
                    break
            else:
                buffered.append(message)

        async def replay_receive() -> dict[str, Any]:
            if buffered:
                return buffered.pop(0)
            return {"type": "http.disconnect"}

        await self.app(scope, replay_receive, send)


def create_app() -> RequestGuard:
    """Create the standalone ASGI app without touching production adapters."""
    transport_security = TransportSecuritySettings(
        allowed_hosts=["127.0.0.1", "localhost", "identity.kenigevents.ru"]
    )
    app = mcp.streamable_http_app(
        json_response=True, stateless_http=True,
        max_request_body_size=_MAX_BODY_BYTES,
        transport_security=transport_security,
    )
    app.routes.append(WebSocketRoute("/kaggle/ws", worker.serve))
    return RequestGuard(app)


def main() -> None:
    import uvicorn

    port = int(os.environ.get("GOAL_MEMORY_LAB_PORT", "7321"))
    if not 1 <= port <= 65535:
        raise ValueError("GOAL_MEMORY_LAB_PORT must be a valid TCP port")
    uvicorn.run(
        create_app(), host="127.0.0.1", port=port,
        access_log=False, server_header=False, log_level="info",
    )


if __name__ == "__main__":
    main()
