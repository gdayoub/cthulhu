"""Small OpenAI-compatible HTTP client shared by the local model roles.

A GET may discover the model name. Only chat() makes an inference request.
The authorization header stays in memory and never enters a saved journal.
"""

from datetime import datetime, timezone
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def now():
    return datetime.now(timezone.utc).isoformat()


class ModelClient:
    def __init__(self, *, local_model=None):
        if local_model:
            # The live presenter has verified this ID on loopback. Keep it local
            # even if the optional research experiments use a different provider.
            self.base = "http://127.0.0.1:9931/v1"
            self.timeout = int(os.getenv("CTHULHU_TIMEOUT", "120"))
            self._headers = {"Content-Type": "application/json"}
            self.settings = dict(
                model=local_model, temperature=0, response_format={"type": "json_object"}
            )
            return
        self.base = os.getenv("CTHULHU_BASE_URL", "http://127.0.0.1:9931/v1").rstrip("/")
        url = urlsplit(self.base)
        local = url.hostname in ("localhost", "127.0.0.1")
        if (
            not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
            or not (url.scheme == "https" or (local and url.scheme == "http"))
        ):
            raise ValueError("Use a clean HTTPS endpoint or local HTTP")
        self.timeout = int(os.getenv("CTHULHU_TIMEOUT", "120"))
        self._headers = {"Content-Type": "application/json"}
        key = os.getenv("CTHULHU_API_KEY")
        if url.hostname == "integrate.api.nvidia.com":
            key = key or os.getenv("NVIDIA_API_KEY")
        if key:
            self._headers["Authorization"] = "Bearer " + key

        model = os.getenv("CTHULHU_MODEL")
        if not model:
            if not local:
                raise ValueError("Set CTHULHU_MODEL")
            request = Request(self.base + "/models", headers=self._headers, method="GET")
            with urlopen(request, timeout=self.timeout) as reply:
                ids = [m["id"] for m in json.load(reply)["data"]]
            if len(ids) != 1:
                raise ValueError("Set CTHULHU_MODEL to one advertised model")
            model = ids[0]
        self.settings = dict(model=model, temperature=0, response_format={"type": "json_object"})

    @property
    def endpoint(self):
        return self.base + "/chat/completions"

    def chat(self, body):
        """POST one model request. Set a breakpoint here to see the exact JSON."""
        request = Request(
            self.endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers=self._headers,
            method="POST",
        )
        with urlopen(request, timeout=self.timeout) as response:
            return json.load(response)
