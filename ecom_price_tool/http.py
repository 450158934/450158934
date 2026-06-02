from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass
from typing import Any

import requests


DEFAULT_UA_POOL = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]


@dataclass(frozen=True)
class HttpClient:
    timeout_s: int = 12
    max_retries: int = 2
    sleep_base_s: float = 0.6

    def get_text(self, url: str, *, headers: dict[str, str] | None = None) -> str:
        resp = self._request("GET", url, headers=headers)
        return resp.text

    def get_json(self, url: str, *, headers: dict[str, str] | None = None) -> Any:
        resp = self._request("GET", url, headers=headers)
        return resp.json()

    def _request(self, method: str, url: str, *, headers: dict[str, str] | None = None) -> requests.Response:
        last_exc: Exception | None = None
        for i in range(self.max_retries + 1):
            try:
                h = {"User-Agent": random.choice(DEFAULT_UA_POOL)}
                if headers:
                    h.update(headers)
                resp = requests.request(method, url, timeout=self.timeout_s, headers=h)
                resp.raise_for_status()
                return resp
            except Exception as e:
                last_exc = e
                if i >= self.max_retries:
                    raise
                time.sleep(self.sleep_base_s * (2**i) + random.random() * 0.2)
        raise RuntimeError(last_exc)


def safe_json_loads(s: str) -> Any:
    return json.loads(s)
