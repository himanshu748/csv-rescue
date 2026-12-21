"""Optional browser companion; the primary workflow runs inside ASI:One."""
import argparse
import csv
import io
from itertools import islice
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

from rescue import MAX_BYTES, CsvError, rescue

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / "static" / "sample.csv").read_bytes()
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/app.css": ("app.css", "text/css; charset=utf-8"),
         "/app.js": ("app.js", "text/javascript; charset=utf-8"),
         "/sample.csv": ("sample.csv", "text/csv; charset=utf-8")}
PUBLIC_DEMO = True


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, fmt, *args):
        return

    def send_bytes(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, obj):
        self.send_bytes(status, json.dumps(obj).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/status":
            return self.send_json(200, {"uploadEnabled": not PUBLIC_DEMO})
        if path not in FILES:
            return self.send_json(404, {"error": "Not found."})
        name, mime = FILES[path]
        self.send_bytes(200, (ROOT / "static" / name).read_bytes(), mime)

    def read_csv(self):
        if self.headers.get_content_type() != "text/csv":
            raise CsvError("Expected a text/csv request.")
        if self.headers.get("Transfer-Encoding") is not None:
            raise CsvError("Streamed requests are not supported.")
        value = self.headers.get("Content-Length", "")
        if not re.fullmatch(r"[0-9]{1,7}", value):
            raise CsvError("Missing or invalid request length.")
        size = int(value)
        if size > MAX_BYTES:
            raise CsvError("This file exceeds the 128 KB limit.")
        data = self.rfile.read(size)
        if len(data) != size:
            raise CsvError("Upload ended early.")
        return data

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/rescue", "/api/sample"):
            return self.send_json(404, {"error": "Not found."})
        if path == "/api/rescue" and PUBLIC_DEMO:
            return self.send_json(403, {"error": "The public preview only processes the built-in synthetic sample."})
        try:
            start = time.monotonic()
            is_sample = path == "/api/sample"
            report = rescue(SAMPLE if is_sample else self.read_csv())
            review_rows = csv.reader(io.StringIO(report["reviewCsv"], newline=""))
            next(review_rows)
            payload = {"report": report, "reviewRows": list(islice(review_rows, 8)),
                       "elapsedMs": round((time.monotonic() - start) * 1000)}
            if is_sample:
                payload["sourceCsv"] = SAMPLE.decode("utf-8")
            return self.send_json(200, payload)
        except CsvError as err:
            return self.send_json(400, {"error": str(err)})
        except (BrokenPipeError, ConnectionResetError):
            return
        except TimeoutError:
            return self.send_json(408, {"error": "The request timed out."})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--public-demo", action="store_true", help="Disable uploads and run only the synthetic sample.")
    args = parser.parse_args()
    PUBLIC_DEMO = args.public_demo or args.host not in ("127.0.0.1", "localhost")
    print(f"CSV Rescue at http://{args.host}:{args.port} (public demo: {PUBLIC_DEMO})", flush=True)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
