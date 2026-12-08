#!/usr/bin/env python3
"""HQ receiver: a stand-in for Azure until the cloud side exists.

Run it on srv-web01. It accepts batches from the edge collector, ignores
records it has already stored (so a resent batch after a dropped reply
doesn't create duplicates), and appends new ones to a JSON Lines file.

  POST /ingest   {"site": "...", "records": [{"id": "...", ...}, ...]}
  GET  /         {"total_records": N}
"""
import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
OUT = os.environ.get("OUT", os.path.expanduser("~/hq-data/received.jsonl"))
MAX_BODY = 5_000_000

seen = set()
lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def load_seen():
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try:
                    seen.add(json.loads(line)["id"])
                except (ValueError, KeyError):
                    pass


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/ingest":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BODY:
                return self._send(413, {"error": "batch too large"})
            payload = json.loads(self.rfile.read(length))
            records = payload["records"]
            site = str(payload.get("site", "unknown"))
        except (ValueError, KeyError, TypeError):
            return self._send(400, {"error": "bad payload"})
        new = dup = 0
        with lock, open(OUT, "a") as f:
            for r in records:
                rid = r.get("id") if isinstance(r, dict) else None
                if not rid or rid in seen:
                    dup += 1
                    continue
                seen.add(rid)
                f.write(json.dumps(r) + "\n")
                new += 1
            total = len(seen)
        print(f"{now()} [hq] site={site} src={self.client_address[0]} new={new} duplicates={dup} total={total}", flush=True)
        self._send(200, {"accepted": new, "duplicates": dup})

    def do_GET(self):
        if self.path == "/":
            with lock:
                total = len(seen)
            return self._send(200, {"total_records": total})
        self._send(404, {"error": "not found"})

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    load_seen()
    print(f"{now()} [hq] listening on :{PORT}, writing to {OUT} ({len(seen)} records already stored)", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
