"""Live-ASGI tests for the isolated Lab's authenticated Kaggle WSS channel."""
from __future__ import annotations

import base64
import hashlib
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from goal_memory_mcp.lab_server import AckMismatch, WorkerDisconnected, create_app, lab_info, worker


TOKEN = "a" * 64
RUN = {
    "type": "ATTACH",
    "protocol_version": 1,
    "run_id": "kernel-run-20270101",
    "launch_nonce": "launch-nonce-20270101",
    "runtime_incarnation": "runtime-incarnation-01",
}


class KaggleWssChannelTests(unittest.TestCase):
    def setUp(self) -> None:
        worker.__init__()

    def tearDown(self) -> None:
        worker.__init__()

    def connect(self, client: TestClient):
        return client.websocket_connect(
            "/kaggle/ws",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )

    def attach(self, websocket) -> dict:
        websocket.send_json(RUN)
        welcome = websocket.receive_json()
        self.assertEqual(welcome["type"], "WELCOME")
        self.assertEqual(welcome["protocol_version"], 1)
        self.assertEqual(welcome["connection_generation"], 1)
        return welcome

    def test_worker_route_rejects_missing_bearer(self) -> None:
        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                with self.assertRaises(Exception):
                    with client.websocket_connect("/kaggle/ws"):
                        pass

    def test_multi_kilobyte_chatgpt_payload_is_delivered_and_exactly_acknowledged(self) -> None:
        payload = (b"ChatGPT-originated payload / sequence 1 / " * 64)[:2048]
        message_id = "gmlabtest01"
        sequence = 1
        digest = hashlib.sha256(payload).hexdigest()
        encoded = base64.b64encode(payload).decode("ascii")

        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                with self.connect(client) as websocket:
                    welcome = self.attach(websocket)
                    opened = client.portal.call(
                        worker.echo_control,
                        f"G1|O|{message_id}|{sequence}|{len(payload)}|{digest}",
                    )
                    self.assertEqual(opened["status"], "opened")
                    for index, start in enumerate(range(0, len(encoded), 88)):
                        fragment = encoded[start:start + 88]
                        accepted = client.portal.call(
                            worker.echo_control,
                            f"G1|D|{message_id}|{index}|{fragment}",
                        )
                        self.assertEqual(accepted["status"], "fragment_accepted")

                    pending = client.portal.start_task_soon(
                        worker.echo_control, f"G1|S|{message_id}"
                    )
                    dispatch = websocket.receive_json()
                    self.assertEqual(dispatch["type"], "PAYLOAD")
                    self.assertEqual(dispatch["connection_generation"], welcome["connection_generation"])
                    self.assertEqual(dispatch["message_id"], message_id)
                    self.assertEqual(dispatch["sequence"], sequence)
                    self.assertEqual(dispatch["byte_count"], len(payload))
                    self.assertEqual(dispatch["sha256"], digest)
                    self.assertEqual(base64.b64decode(dispatch["payload_b64"]), payload)

                    websocket.send_json({
                        "type": "ACK",
                        "protocol_version": 1,
                        "connection_generation": welcome["connection_generation"],
                        "message_id": message_id,
                        "sequence": sequence,
                        "byte_count": len(payload),
                        "sha256": digest,
                        "status": "received",
                    })
                    receipt = pending.result(timeout=5)

                    self.assertEqual(receipt["status"], "delivered")
                    self.assertEqual(receipt["ack"]["message_id"], message_id)
                    self.assertEqual(receipt["ack"]["sha256"], digest)
                    self.assertEqual(receipt["byte_count"], 2048)
                    self.assertEqual(worker.last_sequence, 1)
                    self.assertIsNone(worker.uncertain)

    def test_wrong_ack_is_rejected_and_delivery_is_marked_unknown(self) -> None:
        payload = b"ack-mismatch-test"
        digest = hashlib.sha256(payload).hexdigest()
        message_id = "gmlabwrong01"

        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                with self.connect(client) as websocket:
                    welcome = self.attach(websocket)
                    pending = client.portal.start_task_soon(
                        worker.send_payload, message_id, 1, payload
                    )
                    dispatch = websocket.receive_json()
                    self.assertEqual(dispatch["type"], "PAYLOAD")
                    websocket.send_json({
                        "type": "ACK",
                        "protocol_version": 1,
                        "connection_generation": welcome["connection_generation"],
                        "message_id": message_id,
                        "sequence": 1,
                        "byte_count": len(payload),
                        "sha256": "0" * 64,
                        "status": "received",
                    })
                    with self.assertRaises(AckMismatch):
                        pending.result(timeout=5)
                    self.assertEqual(worker.last_sequence, 0)
                    self.assertIsNotNone(worker.uncertain)
                    self.assertEqual(worker.uncertain["message_id"], message_id)

    def test_out_of_order_fragment_is_rejected(self) -> None:
        payload = b"some bytes"
        message_id = "gmlaborder01"
        digest = hashlib.sha256(payload).hexdigest()
        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                opened = client.portal.call(
                    worker.echo_control,
                    f"G1|O|{message_id}|1|{len(payload)}|{digest}",
                )
                self.assertEqual(opened["status"], "opened")
                with self.assertRaises(ValueError):
                    client.portal.call(
                        worker.echo_control,
                        f"G1|D|{message_id}|1|{base64.b64encode(payload).decode()}",
                    )


    def test_new_runtime_incarnation_resets_sequence_but_preserves_guards(self) -> None:
        previous_payload = b"previous-runtime-message"
        previous_digest = hashlib.sha256(previous_payload).hexdigest()
        worker.runtime_incarnation = RUN["runtime_incarnation"]
        worker.last_sequence = 3
        worker.recent["gmlabprior01"] = {
            "message_id": "gmlabprior01",
            "sequence": 3,
            "byte_count": len(previous_payload),
            "sha256": previous_digest,
            "status": "delivered",
            "ack": {"status": "received"},
        }
        worker.uncertain = {
            "message_id": "gmlabuncert1",
            "sequence": 4,
            "byte_count": 1,
            "sha256": hashlib.sha256(b"?").hexdigest(),
        }
        worker.assembly = {"message_id": "old-fragments", "expires_at": float("inf")}
        fresh_run = {**RUN, "runtime_incarnation": "runtime-incarnation-02"}

        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                with self.connect(client) as websocket:
                    websocket.send_json(fresh_run)
                    welcome = websocket.receive_json()
                    self.assertEqual(welcome["type"], "WELCOME")
                    self.assertEqual(worker.last_sequence, 0)
                    self.assertIsNone(worker.assembly)
                    self.assertIn("gmlabprior01", worker.recent)
                    self.assertIsNotNone(worker.uncertain)
                    self.assertEqual(lab_info()["last_sequence"], 0)
                    self.assertEqual(lab_info()["pending_acknowledgements"], 0)

                    duplicate = client.portal.call(
                        worker.echo_control,
                        f"G1|O|gmlabprior01|3|{len(previous_payload)}|{previous_digest}",
                    )
                    self.assertEqual(duplicate["status"], "already_delivered")
                    self.assertTrue(duplicate["duplicate"])
                    with self.assertRaisesRegex(
                        WorkerDisconnected, "prior_delivery_outcome_unknown"
                    ):
                        client.portal.call(worker.send_payload, "gmlabnew001", 1, b"new")

    def test_same_runtime_reconnect_preserves_sequence(self) -> None:
        worker.runtime_incarnation = RUN["runtime_incarnation"]
        worker.last_sequence = 3

        with patch.dict("os.environ", {"GOAL_MEMORY_LAB_WORKER_TOKEN": TOKEN}):
            with TestClient(create_app()) as client:
                with self.connect(client) as websocket:
                    websocket.send_json(RUN)
                    welcome = websocket.receive_json()
                    self.assertEqual(welcome["type"], "WELCOME")
                    self.assertEqual(worker.last_sequence, 3)
                    self.assertEqual(lab_info()["last_sequence"], 3)


if __name__ == "__main__":
    unittest.main()
