#!/usr/bin/env python3
"""Minimal Python stdlib static HTTP server applying exact Cloudflare Pages `site/_headers`.

Used by `tests_e2e/test_atlas_e2e.py` so Playwright verifies the TraceProof Atlas under
the exact production Content-Security-Policy and security headers.
"""

from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path


def parse_headers_file(headers_path: Path) -> list[tuple[str, str]]:
    """Parse global (`/*`) headers from a Cloudflare Pages `_headers` file."""
    pairs: list[tuple[str, str]] = []
    in_global = False
    for raw_line in headers_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw_line[0].isspace():
            in_global = stripped == "/*"
            continue
        if in_global and ":" in stripped:
            name, val = stripped.split(":", 1)
            pairs.append((name.strip(), val.strip()))
    if not pairs:
        raise ValueError(f"No global '/*' headers found in {headers_path}")
    return pairs


class StrictHeaderHandler(http.server.SimpleHTTPRequestHandler):
    """Static file handler that injects exact `site/_headers` on every response."""

    extra_headers: list[tuple[str, str]] = []

    def end_headers(self) -> None:
        for k, v in self.extra_headers:
            self.send_header(k, v)
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


class AtlasTestServer:
    """Context manager running StrictHeaderHandler on 127.0.0.1 with an ephemeral port."""

    def __init__(self, site_dir: Path) -> None:
        self.site_dir = site_dir.resolve()
        self.headers_path = self.site_dir / "_headers"
        self.headers = parse_headers_file(self.headers_path)
        self._httpd: http.server.ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.base_url: str = ""

    def __enter__(self) -> "AtlasTestServer":
        headers_copy = list(self.headers)

        class _BoundHandler(StrictHeaderHandler):
            extra_headers = headers_copy

        handler_factory = functools.partial(_BoundHandler, directory=str(self.site_dir))
        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_factory)
        port = self._httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=3.0)
            self._thread = None
