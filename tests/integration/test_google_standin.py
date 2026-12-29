"""The real Google library against a fake server on this computer. Nothing reaches Google."""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from assistant import config

pytestmark = pytest.mark.step_1


class FakeGoogle(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.requests = []
        self.chance = 0.04
        self.size = 768
        self.bad_json = set()  # models that answer in plain words
        self.status = {}  # path part -> HTTP status to fail with


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        self.rfile.read(int(self.headers.get("content-length", 0)))
        path = self.path
        server.requests.append(path)
        for part, status in server.status.items():
            if part in path:
                return self._send(status, {"error": {"code": status, "message": "refused"}})
        if path.endswith("/decisions"):
            answer = {"type": "noul", "noul": server.chance, "confidence": 0.9}
            return self._send(200, {"answers": {"emergency": answer}})
        if "mbedContent" in path:
            vector = {"values": [0.1] * server.size}
            return self._send(200, {"embeddings": [vector], "embedding": vector})
        text = '{"answer": "ok"}'
        if any(model in path for model in server.bad_json):
            text = "Sure, here you go."
        content = {"role": "model", "parts": [{"text": text}]}
        return self._send(200, {"candidates": [{"content": content, "finishReason": "STOP"}]})

    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def google():
    server = FakeGoogle()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def check_models(google, key="not-a-real-key"):
    local = "127.0.0.1,localhost"
    env = {
        **os.environ,
        "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{google.server_port}",
        # A dead proxy: a request that ignored the address above could not leave.
        "HTTP_PROXY": "http://127.0.0.1:9",
        "HTTPS_PROXY": "http://127.0.0.1:9",
        "ALL_PROXY": "http://127.0.0.1:9",
        "NO_PROXY": local,
        "no_proxy": local,
    }
    if key is not None:
        env["GEMINI_API_KEY"] = key
    return subprocess.run(
        [sys.executable, "scripts/check_models.py"],
        cwd=config.ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )


def lines(result):
    return [line.split()[:3] for line in result.stdout.splitlines()]


def test_ac1_2_1_one_ok_line_per_job(google):
    result = check_models(google)
    assert result.returncode == 0, result.stdout + result.stderr
    assert lines(result) == [
        ["OK", "answer", "gemini-3.5-flash-lite"],
        ["OK", "safety", "gemini-decision-2"],
        ["OK", "embeddings", "gemini-embedding-2"],
        ["OK", "marker", "gemma-4-31b-it"],
    ]
    assert result.stdout.splitlines()[1].endswith(" s)")
    assert len(google.requests) == 4


@pytest.mark.parametrize("chance, size, failing", [(1.5, 768, "safety"), (0.5, 3, "embeddings")])
def test_ac1_2_1_wrong_reply_is_a_fail_line(google, chance, size, failing):
    google.chance, google.size = chance, size
    result = check_models(google)
    assert result.returncode == 1
    assert [line[1] for line in lines(result) if line[0] == "FAIL"] == [failing]


def test_ac1_2_2_plain_words_from_gemma_uses_the_backup(google):
    google.bad_json = {"gemma-4-31b-it"}
    result = check_models(google)
    assert result.returncode == 0, result.stdout + result.stderr
    assert ["FAIL", "marker", "gemma-4-31b-it:"] in lines(result)
    assert ["OK", "marker", "gemini-3.1-flash-lite"] in lines(result)
    assert result.stdout.splitlines()[-1] == "Use the backup marker"


def test_bug001_busy_gemma_says_try_again_not_switch(google):
    google.status = {"gemma-4-31b-it": 503}
    result = check_models(google)
    assert result.returncode == 0, result.stdout + result.stderr
    assert ["OK", "marker", "gemini-3.1-flash-lite"] in lines(result)
    assert result.stdout.splitlines()[-1] == "gemma-4-31b-it is busy. Try again later."
    assert "Use the backup marker" not in result.stdout


@pytest.mark.parametrize(
    "part, status, calls",
    [(":generateContent", 400, 1), ("/decisions", 503, 2), ("mbedContent", 503, 3)],
)
def test_only_our_code_retries(google, part, status, calls):
    """The library's own retries must be off: 400 once, decide twice, embed three times."""
    google.status = {part: status}
    check_models(google)
    seen = [p for p in google.requests if part in p]
    if part == ":generateContent":
        seen = [p for p in seen if "gemini-3.5-flash-lite" in p]
    assert len(seen) == calls


@pytest.mark.parametrize("key", [None, ""])
def test_ac1_2_3_no_key_says_so_and_sends_nothing(google, key):
    result = check_models(google, key)
    assert result.stdout.strip() == "No key found. Add GEMINI_API_KEY to .env"
    assert result.returncode == 1
    assert google.requests == []


@pytest.mark.parametrize("status", [429, 500])
def test_bug001_other_busy_replies_also_say_try_again(google, status):
    """TC-BUG-001-2"""
    google.status = {"gemma-4-31b-it": status}
    result = check_models(google)
    assert result.stdout.splitlines()[-1] == "gemma-4-31b-it is busy. Try again later."
    assert "Use the backup marker" not in result.stdout


def test_bug001_busy_gemma_and_failing_backup_is_a_fail(google):
    """TC-BUG-001-3"""
    google.status = {"gemma-4-31b-it": 503, "gemini-3.1-flash-lite": 503}
    result = check_models(google)
    assert result.returncode == 1
    assert "gemma-4-31b-it is busy. Try again later." in result.stdout
    assert "Use the backup marker" not in result.stdout
