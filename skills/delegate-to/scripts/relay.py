"""One job's host-side, authenticated loopback transport to Surplus."""

import hmac
import http.client
import json
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from workspace import CLI

HOST = "api.surplusintelligence.ai"
CHAT = "/v1/chat/completions"
PROTECTED = {"seller_private", "zero_retention", "confidential"}
MAX_BODY = 16 * 1024 * 1024


class RelayError(RuntimeError):
    """Only fixed diagnostic strings, never request content or provider errors."""


def _load_key():
    with tempfile.TemporaryDirectory(dir="/private/tmp") as empty:
        result = subprocess.run(
            [str(CLI), "auth", "export", "surplus", "--standalone"], cwd=empty,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=15, check=False,
        )
    try:
        matches = [r["value"]["key"] for r in json.loads(result.stdout)
                   if r["integrationID"] == "surplus" and r["active"] is True]
        if result.returncode == 0 and len(matches) == 1:
            key = matches[0]
            if isinstance(key, str) and key.isascii() and key.isprintable() and key:
                return key
    except (TypeError, KeyError, ValueError):
        pass
    raise RelayError("a single active Surplus sign-in is required")


def _approved_body(raw, target):
    body = json.loads(raw)
    fields = {"model", "messages", "stream", "stream_options", "tools", "max_completion_tokens"}
    if not isinstance(body, dict) or body.get("model") != target.model or body.keys() - fields:
        raise ValueError
    if not isinstance(body.get("messages"), list) or not body["messages"]:
        raise ValueError
    for message in body["messages"]:
        if not isinstance(message, dict) or message.get("role") not in {
            "system", "developer", "user", "assistant", "tool"
        }:
            raise ValueError
        content = message.get("content")
        if isinstance(content, list):
            if any(not isinstance(p, dict) or p.get("type") != "text"
                   or not isinstance(p.get("text"), str) for p in content):
                raise ValueError
        elif content is not None and not isinstance(content, str):
            raise ValueError
    if not isinstance(body.get("tools", []), list) or any(
        not isinstance(t, dict) or t.get("type") != "function" for t in body.get("tools", [])
    ):
        raise ValueError
    body.update(provider=target.provider_family, min_privacy="seller_private")
    return json.dumps(body, allow_nan=False).encode()


class SurplusRelay:
    """Use once as a context manager. deadline is absolute time.monotonic()."""

    def __init__(self, target, *, request_limit=None, deadline=None):
        self.target = target
        if request_limit is not None and (type(request_limit) is not int or request_limit < 1):
            raise ValueError("request limit must be a positive integer")
        self.request_limit = request_limit
        self.deadline = deadline
        self.requests = 0
        self.receipts = []
        self.failure = None
        self.token = secrets.token_urlsafe(32)
        self._closed = threading.Event()
        self._serial = threading.Lock()
        self._socket_lock = threading.Lock()
        self._active_socket = None

    def __enter__(self):
        self._key = _load_key()
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.relay = self
        self.port = self._server.server_port
        self._thread = threading.Thread(target=self._server.serve_forever, args=(0.05,), daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._closed.set()
        with self._socket_lock:
            if self._active_socket is not None:
                try:
                    self._active_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()
        self._key = None

    def _timeout(self):
        if self._closed.is_set():
            raise RelayError("relay closed")
        if self.deadline is None:
            return 120
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise RelayError("job deadline reached")
        return min(120, remaining)

    @contextmanager
    def _request(self, method, path, body=None):
        # HTTPSConnection does not follow redirects or read proxy environment variables.
        conn = http.client.HTTPSConnection(HOST, timeout=self._timeout())
        try:
            conn.connect()
            with self._socket_lock:
                self._timeout()
                self._active_socket = conn.sock
                headers = {"Authorization": "Bearer " + self._key}
                if body is not None:
                    self.requests += 1  # Includes ambiguous writes and failed attempts.
                    headers["Content-Type"] = "application/json"
            conn.request(method, path, body=body, headers=headers)
            with conn.getresponse() as response:
                if response.status != 200:
                    raise RelayError(f"Surplus {path} returned HTTP {response.status}")
                yield response
        finally:
            with self._socket_lock:
                self._active_socket = None
            conn.close()

    def _metadata(self, path):
        with self._request("GET", path) as response:
            raw = response.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise RelayError("Surplus policy response was too large")
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            raise RelayError("invalid Surplus policy response")
        return obj

    def _check_policy(self):
        providers = self._metadata("/v1/buyer/providers").get("items")
        if not isinstance(providers, list):
            raise RelayError("cannot verify buyer provider routes")
        for p in providers:
            if not isinstance(p, dict) or "model" not in p or type(p.get("active")) is not bool:
                raise RelayError("cannot verify buyer provider routes")
            if p["active"] and p["model"] in (self.target.model, None):
                raise RelayError("a buyer priority or fallback provider can override marketplace privacy")
        if self._metadata("/v1/buyer/preferences").get("min_privacy_available") is not True:
            raise RelayError("Surplus privacy enforcement is unavailable")

    def _forward(self, body, client):
        # Title generation and main inference can overlap. No subsequent POST may
        # begin until the previous request's route has been checked.
        with self._serial:
            if self.failure:
                client.reject(409)
                return
            try:
                self._timeout()
                if self.request_limit is not None and self.requests >= self.request_limit:
                    raise RelayError("job model request limit reached")
                self._check_policy()
                with self._request("POST", CHAT, body) as response:
                    receipt = {name: response.getheader(name) for name in
                               ("x-si-served-by", "x-si-provider-family", "x-si-privacy-level")}
                    if (receipt["x-si-served-by"] != "marketplace"
                            or receipt["x-si-provider-family"] != self.target.provider_family
                            or receipt["x-si-privacy-level"] not in PROTECTED):
                        raise RelayError("Surplus serving route or privacy evidence failed")
                    mime = response.getheader("Content-Type", "").split(";")[0].strip()
                    if mime not in ("text/event-stream", "application/json"):
                        raise RelayError("unexpected Surplus response format")
                    self.receipts.append(receipt)
                    client.send_response(200)
                    client.send_header("Content-Type", mime)
                    client.end_headers()
                    client.started = True
                    while chunk := response.read1(64 * 1024):
                        self._timeout()
                        client.wfile.write(chunk)
            except (RelayError, OSError, http.client.HTTPException, ValueError, RecursionError) as exc:
                self.failure = str(exc) if isinstance(exc, RelayError) else "relay transport failed"
                if not client.started:
                    client.reject(409)


class _Handler(BaseHTTPRequestHandler):
    timeout = 15
    started = False

    def log_message(self, *_):
        pass

    def reject(self, status):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        relay = self.server.relay
        supplied = self.headers.get("Authorization", "").encode("latin-1")
        if not hmac.compare_digest(supplied, ("Bearer " + relay.token).encode()):
            return self.reject(401)
        if self.path != CHAT:
            return self.reject(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (not 0 < size <= MAX_BODY or self.headers.get("Transfer-Encoding")
                    or self.headers.get_content_type() != "application/json"):
                raise ValueError
            body = _approved_body(self.rfile.read(size), relay.target)
        except (ValueError, RecursionError):
            return self.reject(400)
        relay._forward(body, self)
