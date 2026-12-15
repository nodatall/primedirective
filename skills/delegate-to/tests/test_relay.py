import http.client
import io
import json
import sys
import time
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import relay
from targets import resolve_target

NEON = resolve_target("neon")


class Response(io.BytesIO):
    def __init__(self, data, headers=None, *, status=200):
        super().__init__(data)
        self.status = status
        self.headers = Message()
        for name, value in (headers or {}).items():
            self.headers[name] = value

    def getheader(self, name, default=None):
        return self.headers.get(name, default)


PROTECTED_HEADERS = {"x-si-served-by": "marketplace", "x-si-provider-family": "openrouter",
                     "x-si-privacy-level": "seller_private"}
ANSWER = b'{"choices":[{"message":{"content":"fixture answer"},"finish_reason":"stop"}]}'


def stream(*choices):
    return b"".join(b"data: " + json.dumps({"choices": [choice]}).encode() + b"\n\n"
                    for choice in choices) + b"data: [DONE]\n\n"


class Upstream:
    def __init__(self, respond):
        self.respond = respond
        self.paths = []

    def connection(self, host, *, timeout):
        if host != relay.HOST:
            raise AssertionError(f"unexpected upstream host {host}")
        conn = Mock()
        conn.sock.settimeout.side_effect = lambda seconds: setattr(self, "timeout", seconds)
        self.timeout = timeout

        def request(method, path, body, headers):
            self.paths.append(path)
            conn.getresponse.side_effect = lambda: self.respond(path, body)

        conn.request.side_effect = request
        return conn


def policy_response(path, payload, *, mime="application/json", next_policy=None):
    if path.endswith("providers"):
        return Response(b'{"items":[]}')
    if path.endswith("preferences"):
        allowed = True if next_policy is None else next(next_policy)
        return Response(json.dumps({"min_privacy_available": allowed}).encode())
    return Response(payload, PROTECTED_HEADERS | {"Content-Type": mime})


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
    def test_slow_review_headers_and_caller_deadline(self):
        # Simulate 150 seconds of model work without sleeping or contacting Surplus.
        def respond(path, raw):
            if path == relay.CHAT and upstream.timeout < 150:
                raise TimeoutError("private upstream details")
            return policy_response(path, ANSWER)

        for limit in (None, 30):
            upstream = Upstream(respond)
            deadline = time.monotonic() + limit if limit else None
            with self.subTest(limit=limit), patch.object(relay, "_load_key", return_value="synthetic"), \
                    patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                    relay.SurplusRelay(resolve_target("carbon"), plan_review=True, deadline=deadline) as job:
                if limit:
                    with self.assertRaisesRegex(relay.RelayError, "timed out while waiting for response headers"):
                        job.review_plan("review this skill")
                    self.assertLessEqual(upstream.timeout, limit)
                else:
                    self.assertEqual(job.review_plan("review this skill"), "fixture answer")
                self.assertEqual(upstream.paths.count(relay.CHAT), 1)

    def test_failed_eighth_review_request_is_identifiable_and_never_replayed(self):
        def respond(path, raw):
            if path == relay.CHAT and job.requests == 8:
                raise TimeoutError("private upstream details")
            return policy_response(path, ANSWER)

        upstream = Upstream(respond)
        with patch.object(relay, "_load_key", return_value="synthetic"), \
                patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                relay.SurplusRelay(resolve_target("carbon"), review=True) as job:
            for _ in range(7):
                job._exchange(b"{}")
            before = time.time()
            client = Mock(started=False)
            job._forward(b"{}", client)
            self.assertEqual(job.failure, "model request 8 timed out while waiting for response headers")
            self.assertGreaterEqual(job.billing_receipts[-1]["started_at"], before)
            self.assertNotIn("buyer_cost_micro", job.billing_receipts[-1])
            job._forward(b"{}", client)
            self.assertEqual(upstream.paths.count(relay.CHAT), 8)
            self.assertEqual(len(job.receipts), 7)

    def test_direct_plan_stream_preserves_text_billing_and_route_without_tools(self):
        payload = stream({"delta": {"reasoning_content": "private", "content": "first"}},
                         {"delta": {"content": "\n"}},
                         {"delta": {"content": "second"}, "finish_reason": "stop"})
        payload = payload.replace(b"data: [DONE]", b'data: {"usage":{"buyer_cost_micro":73}}\n\ndata: [DONE]')

        def respond(path, raw):
            if path == relay.CHAT:
                body = json.loads(raw)
                self.assertEqual(body["model"], "gemini-4-" + alias)
                self.assertEqual(body["reasoning"], {"effort": "high"})
                self.assertEqual(body["provider"], "openrouter")
                self.assertEqual(body["min_privacy"], "seller_private")
                self.assertEqual(body["stream_options"], {"include_usage": True})
                self.assertNotIn("tools", body)
                self.assertEqual(body["messages"][-1], {"role": "user", "content": "plan"})
            return policy_response(path, payload, mime="text/event-stream")

        for alias in ("carbon", "neon"):
            upstream = Upstream(respond)
            with self.subTest(alias=alias), patch.object(relay, "_load_key", return_value="synthetic"), \
                    patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                    relay.SurplusRelay(resolve_target(alias), plan_review=True) as job:
                self.assertFalse(hasattr(job, "port"))
                self.assertEqual(job.review_plan("plan"), "first\nsecond")
                self.assertEqual(job.billing_receipts, [{"buyer_cost_micro": 73}])
                with self.assertRaisesRegex(relay.RelayError, "limit"):
                    job.review_plan("second")
                self.assertEqual(upstream.paths, ["/v1/buyer/providers", "/v1/buyer/preferences", relay.CHAT])

    def test_direct_plan_no_retry_on_empty_result_or_route_denial(self):
        for allowed in (True, False):
            payload = stream({"delta": {"reasoning_content": "thinking"}, "finish_reason": "stop"})
            payload = payload.replace(b"data: [DONE]", b'data: {"usage":{"buyer_cost_micro":4}}\n\ndata: [DONE]')
            upstream = Upstream(lambda path, raw: policy_response(path, payload, mime="text/event-stream",
                                                                   next_policy=iter([allowed])))
            with patch.object(relay, "_load_key", return_value="synthetic"), \
                    patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                    relay.SurplusRelay(resolve_target("carbon"), plan_review=True) as job:
                with self.assertRaisesRegex(relay.RelayError, "no answer" if allowed else "privacy"):
                    job.review_plan("draft")
                self.assertEqual(upstream.paths.count(relay.CHAT), int(allowed))
                self.assertEqual(job.billing_receipts, [{"buyer_cost_micro": 4}] if allowed else [])

    def test_controls_and_serving_evidence(self):
        body = {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "fixture"}]}
        headers = PROTECTED_HEADERS | {"Content-Type": "text/event-stream"}
        payload = stream({"delta": {"content": "fixture answer"}, "finish_reason": "stop"})
        for scenario, expected in [
            ("valid", 200), ("paused", 409), ("unverified", 409), ("wrong-family", 409),
            ("wrong-source", 409), ("low-privacy", 409), ("higher-privacy", 200),
            ("buyer-key", 409), ("preflight-redirect", 409), ("model-redirect", 409),
        ]:
            with self.subTest(scenario=scenario):
                def respond(path, raw):
                    if path.endswith("providers"):
                        items = [{"active": True, "model": None}] if scenario == "buyer-key" else []
                        return Response(json.dumps({"items": items}).encode())
                    if path.endswith("preferences"):
                        if scenario == "preflight-redirect":
                            return Response(b"", {"Location": "https://example.invalid/"}, status=302)
                        return Response(json.dumps({"min_privacy_available": scenario != "paused"}).encode())
                    self.assertEqual(json.loads(raw)["provider"], "openrouter")
                    self.assertEqual(json.loads(raw)["min_privacy"], "seller_private")
                    if scenario == "model-redirect":
                        return Response(b"", {"Location": "https://example.invalid/"}, status=307)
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
                    return Response(payload, data)

                upstream = Upstream(respond)
                seen = upstream.paths
                with patch.object(relay, "_load_key", return_value="synthetic"), \
                        patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                        relay.SurplusRelay(NEON, request_limit=1) as job:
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
                        self.assertEqual(data, payload)
                    else:
                        self.assertTrue(job.failure)
                        self.assertEqual(data, b"")
                    self.assertEqual(job.requests, seen.count(relay.CHAT))
                    if scenario in {"preflight-redirect", "model-redirect"}:
                        self.assertIn("HTTP 30", job.failure)
                    count = len(seen)
                    self.assertEqual(request(job, body)[0], 409)
                    self.assertEqual(count, len(seen))

    def test_policy_changes_between_requests(self):
        body = {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "fixture"}]}
        policies = iter([True, False])
        upstream = Upstream(lambda path, raw: policy_response(path, ANSWER, next_policy=policies))

        with patch.object(relay, "_load_key", return_value="synthetic"), \
                patch.object(relay.http.client, "HTTPSConnection", upstream.connection), relay.SurplusRelay(NEON) as job:
            self.assertEqual(request(job, body)[0], 200)
            self.assertEqual(request(job, body)[0], 409)
            self.assertEqual(request(job, body)[0], 409)
            self.assertEqual(upstream.paths, ["/v1/buyer/providers", "/v1/buyer/preferences", relay.CHAT,
                                       "/v1/buyer/providers", "/v1/buyer/preferences"])
            self.assertEqual(job.requests, 1)

    def test_downstream_disconnect_does_not_fail_later_requests(self):
        body = {"model": NEON.model, "messages": [{"role": "user", "content": "fixture"}]}
        for operation in ("end_headers", "wfile.write"):
            with self.subTest(operation=operation):
                upstream = Upstream(lambda path, raw: policy_response(path, ANSWER))
                with patch.object(relay, "_load_key", return_value="synthetic"), \
                        patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                        relay.SurplusRelay(NEON) as job:
                    client = Mock(started=False)
                    client.configure_mock(**{operation + ".side_effect": BrokenPipeError()})
                    job._forward(json.dumps(body).encode(), client)
                    self.assertIsNone(job.failure)
                    client.reject.assert_not_called()
                    self.assertEqual(request(job, body), (200, ANSWER))
                    self.assertEqual(job.requests, 2)

    def test_empty_completions_reject_a_retry_but_tool_calls_continue(self):
        body = {"model": NEON.model, "messages": [{"role": "user", "content": "fixture"}]}
        empty_json = b'{"choices":[{"message":{"content":"   "},"finish_reason":"stop"}]}'
        empty_stream = stream({"delta": {"reasoning_content": "private thinking"}},
                              {"delta": {}, "finish_reason": "length"})
        tools_stream = stream({"delta": {"tool_calls": [{"index": 0, "id": "call_1"}]}},
                              {"delta": {}, "finish_reason": "tool_calls"})
        for payload, mime, productive in (
            (empty_json, "application/json", False),
            (empty_stream, "text/event-stream", False),
            (tools_stream, "text/event-stream", True),
        ):
            with self.subTest(mime=mime, productive=productive):
                upstream = Upstream(lambda path, raw: policy_response(path, payload, mime=mime))
                with patch.object(relay, "_load_key", return_value="synthetic"), \
                        patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                        relay.SurplusRelay(NEON) as job:
                    request(job, body)
                    if productive:
                        self.assertIsNone(job.failure)
                        self.assertEqual(request(job, body), (200, payload))
                    else:
                        self.assertIn("no answer or tool calls", job.failure or "")
                        self.assertEqual(request(job, body)[0], 409)
                    self.assertEqual(job.requests, 2 if productive else 1)

    def test_review_uses_high_effort_and_records_settled_stream_cost(self):
        body = {"model": NEON.model, "messages": [{"role": "user", "content": "fixture"}],
                "stream": True, "stream_options": {"include_usage": False}}
        for finish_reason, incomplete in (
            ("stop", None),
            ("length", "model reached its output limit"),
            (None, "model response ended without a finish reason"),
        ):
            with self.subTest(finish_reason=finish_reason):
                payload = stream({"delta": {"content": "fixture answer"}},
                                 {"delta": {}, "finish_reason": finish_reason})
                usage = b'data: {"choices":[],"usage":{"buyer_cost_micro":4912}}\n\n'
                payload = payload.replace(b"data: [DONE]", usage + b"data: [DONE]")

                def respond(path, raw):
                    if path == relay.CHAT:
                        sent = json.loads(raw)
                        self.assertEqual(sent["reasoning"], {"effort": "high"})
                        self.assertEqual(sent["stream_options"], {"include_usage": True})
                        return Response(payload, PROTECTED_HEADERS | {"Content-Type": "text/event-stream",
                                                                       "x-request-id": "req-123"})
                    return policy_response(path, payload)

                upstream = Upstream(respond)
                with patch.object(relay, "_load_key", return_value="synthetic"), \
                        patch.object(relay.http.client, "HTTPSConnection", upstream.connection), \
                        relay.SurplusRelay(NEON, review=True) as job:
                    self.assertEqual(request(job, body | {"reasoning": {"effort": "low"}})[0], 400)
                    self.assertEqual(request(job, body), (200, payload))
                    self.assertEqual(job.billing_receipts, [{"request_id": "req-123", "buyer_cost_micro": 4912}])
                    if incomplete:
                        self.assertEqual(job.incomplete, incomplete)
                        self.assertEqual(request(job, body)[0], 409)
                        self.assertEqual(job.requests, 1)
                    else:
                        self.assertIsNone(job.incomplete)
                        self.assertEqual(request(job, body)[0], 200)
                        self.assertEqual(job.requests, 2)

    def test_deadline_checks_before_upstream(self):
        with patch.object(relay, "_load_key", return_value="synthetic"), \
                patch.object(relay.SurplusRelay, "_request") as upstream, \
                relay.SurplusRelay(NEON, deadline=time.monotonic() - 1) as job:
            self.assertEqual(request(job, {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "x"}]})[0], 409)
            upstream.assert_not_called()


if __name__ == "__main__":
    unittest.main()
