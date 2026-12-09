import http.client
import io
import json
import sys
import time
import unittest
from contextlib import contextmanager
from email.message import Message
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import relay
from targets import resolve_target

NEON = resolve_target("neon")


class Response(io.BytesIO):
    def __init__(self, data, headers=None):
        super().__init__(data)
        self.headers = Message()
        for name, value in (headers or {}).items():
            self.headers[name] = value

    def getheader(self, name, default=None):
        return self.headers.get(name, default)


def request(job, body, *, token=None, path=relay.CHAT):
    conn = http.client.HTTPConnection("127.0.0.1", job.port, timeout=3)
    try:
        conn.request("POST", path, json.dumps(body),
                     {"Authorization": "Bearer " + (token or job.token), "Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


class RelayTests(unittest.TestCase):
    def test_controls_and_serving_evidence(self):
        body = {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "fixture"}]}
        headers = {"x-si-served-by": "marketplace", "x-si-provider-family": "openrouter",
                   "x-si-privacy-level": "seller_private", "Content-Type": "text/event-stream"}
        for scenario, expected in [
            ("valid", 200), ("paused", 409), ("unverified", 409), ("wrong-family", 409),
            ("wrong-source", 409), ("low-privacy", 409), ("higher-privacy", 200),
            ("buyer-key", 409), ("preflight-redirect", 409), ("model-redirect", 409),
        ]:
            with self.subTest(scenario=scenario):
                seen = []

                @contextmanager
                def upstream(job, method, path, body=None):
                    seen.append(path)
                    if path.endswith("providers"):
                        items = [{"active": True, "model": None}] if scenario == "buyer-key" else []
                        yield Response(json.dumps({"items": items}).encode())
                    elif path.endswith("preferences"):
                        if scenario == "preflight-redirect":
                            raise relay.RelayError("Surplus policy returned HTTP 302")
                        yield Response(json.dumps({"min_privacy_available": scenario != "paused"}).encode())
                    else:
                        self.assertEqual(json.loads(body)["provider"], "openrouter")
                        self.assertEqual(json.loads(body)["min_privacy"], "seller_private")
                        if scenario == "model-redirect":
                            raise relay.RelayError("Surplus chat returned HTTP 307")
                        data = headers.copy()
                        if scenario == "unverified":
                            del data["x-si-privacy-level"]
                        elif scenario == "wrong-family":
                            data["x-si-provider-family"] = "unknown"
                        elif scenario == "wrong-source":
                            data["x-si-served-by"] = "preferred_key"
                        elif scenario == "low-privacy":
                            data["x-si-privacy-level"] = "none"
                        elif scenario == "higher-privacy":
                            data["x-si-privacy-level"] = "zero_retention"
                        job.requests += 1
                        yield Response(b"data: [DONE]\n\n", data)

                with patch.object(relay, "_load_key", return_value="synthetic"), \
                        patch.object(relay.SurplusRelay, "_request", upstream), relay.SurplusRelay(NEON, request_limit=1) as job:
                    self.assertEqual(request(job, body, token="wrong")[0], 401)
                    self.assertEqual(request(job, body, path="/v1/buyer/preferences")[0], 404)
                    for invalid in [dict(body, provider="other"), dict(body, model="other")]:
                        self.assertEqual(request(job, invalid)[0], 400)
                    self.assertEqual(seen, [])
                    status, data = request(job, body)
                    self.assertEqual(status, expected)
                    if scenario in {"paused", "buyer-key", "preflight-redirect"}:
                        self.assertNotIn(relay.CHAT, seen)
                    if expected == 200:
                        self.assertEqual(len(job.receipts), 1)
                        self.assertEqual(data, b"data: [DONE]\n\n")
                    else:
                        self.assertTrue(job.failure)
                        self.assertEqual(data, b"")
                    count = len(seen)
                    self.assertEqual(request(job, body)[0], 409)
                    self.assertEqual(count, len(seen))

    def test_policy_changes_between_requests(self):
        body = {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "fixture"}]}
        checked = []
        policies = iter([True, False])

        @contextmanager
        def upstream(job, method, path, body=None):
            checked.append(path)
            if path.endswith("providers"):
                yield Response(b'{"items":[]}')
            elif path.endswith("preferences"):
                yield Response(json.dumps({"min_privacy_available": next(policies)}).encode())
            else:
                job.requests += 1
                yield Response(b"{}", {"Content-Type": "application/json",
                                      "x-si-served-by": "marketplace", "x-si-provider-family": "openrouter",
                                      "x-si-privacy-level": "seller_private"})

        with patch.object(relay, "_load_key", return_value="synthetic"), \
                patch.object(relay.SurplusRelay, "_request", upstream), relay.SurplusRelay(NEON) as job:
            self.assertEqual(request(job, body)[0], 200)
            self.assertEqual(request(job, body)[0], 409)
            self.assertEqual(request(job, body)[0], 409)
            self.assertEqual(checked, ["/v1/buyer/providers", "/v1/buyer/preferences", relay.CHAT,
                                       "/v1/buyer/providers", "/v1/buyer/preferences"])
            self.assertEqual(job.requests, 1)

    def test_deadline_checks_before_upstream(self):
        with patch.object(relay, "_load_key", return_value="synthetic"), \
                patch.object(relay.SurplusRelay, "_request") as upstream, \
                relay.SurplusRelay(NEON, deadline=time.monotonic() - 1) as job:
            self.assertEqual(request(job, {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "x"}]})[0], 409)
            upstream.assert_not_called()


if __name__ == "__main__":
    unittest.main()
