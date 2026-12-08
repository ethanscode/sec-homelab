#!/usr/bin/env python3
"""Edge store-and-forward collector.

Collects simulated sensor readings into a local SQLite queue and forwards
them to HQ whenever the link allows. If the DIL link drops, readings keep
piling up on local disk and the queue drains once the link comes back.

Standard library only, so it runs on the stock python image with no pip
installs (nothing to download over a bad link).

Endpoints (port 8080):
  /             dashboard for edge users (refreshes every 2 s)
  /api/status   JSON: link state, queued count, totals
  /healthz      liveness/readiness probe
"""
import html
import json
import os
import random
import signal
import sqlite3
import threading
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SITE_ID = os.environ.get("SITE_ID", "edge-01")
DB_PATH = os.environ.get("DB_PATH", "/data/queue.db")
COLLECT_INTERVAL = float(os.environ.get("COLLECT_INTERVAL", "5"))
SYNC_INTERVAL = float(os.environ.get("SYNC_INTERVAL", "5"))
SYNC_MODE = os.environ.get("SYNC_MODE", "http")  # http | azure-blob
SYNC_URL = os.environ.get("SYNC_URL", "http://10.10.20.10:8000/ingest")
AZURE_SAS = os.environ.get("AZURE_SAS", "")  # azure-blob mode only, from a Secret
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "50"))
SYNC_TIMEOUT = float(os.environ.get("SYNC_TIMEOUT", "5"))
MAX_BACKOFF = float(os.environ.get("MAX_BACKOFF", "30"))
KEEP_SYNCED_HOURS = float(os.environ.get("KEEP_SYNCED_HOURS", "24"))
PORT = int(os.environ.get("PORT", "8080"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


state = {"link": "UNKNOWN", "last_sync": None, "last_error": None, "started": now()}
state_lock = threading.Lock()
stop = threading.Event()


def set_state(**kw):
    with state_lock:
        state.update(kw)


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute(
            "CREATE TABLE IF NOT EXISTS readings ("
            " id TEXT PRIMARY KEY, ts TEXT NOT NULL, body TEXT NOT NULL, synced_at TEXT)"
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_synced ON readings(synced_at)")
        c.execute("CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL)")


def bump(c, name, n=1):
    c.execute(
        "INSERT INTO counters(name, value) VALUES (?, ?) "
        "ON CONFLICT(name) DO UPDATE SET value = value + excluded.value",
        (name, n),
    )


# ---------------------------------------------------------------- collect
_temp = 21.0


def make_reading():
    """One simulated sensor reading: a temperature that drifts slowly."""
    global _temp
    _temp = round(max(-20.0, min(50.0, _temp + random.uniform(-0.5, 0.5))), 2)
    return {"id": str(uuid.uuid4()), "site": SITE_ID, "ts": now(), "sensor": "temp-1", "temp_c": _temp}


def collect_loop():
    while not stop.is_set():
        r = make_reading()
        with db() as c:
            c.execute("INSERT INTO readings(id, ts, body) VALUES (?, ?, ?)", (r["id"], r["ts"], json.dumps(r)))
            bump(c, "collected")
        stop.wait(COLLECT_INTERVAL)


# ------------------------------------------------------------------- sync
def redact(text):
    return text.replace(AZURE_SAS, "<sas-redacted>") if AZURE_SAS else text


def send(batch):
    """Forward one batch. Raises on any failure so the batch stays queued."""
    body = json.dumps({"site": SITE_ID, "records": batch}).encode()
    if SYNC_MODE == "azure-blob":
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        blob = f"{SITE_ID}/{stamp}-{uuid.uuid4().hex[:8]}.json"
        url = f"{SYNC_URL.rstrip('/')}/{blob}?{AZURE_SAS.lstrip('?')}"
        req = urllib.request.Request(
            url, data=body, method="PUT",
            headers={"x-ms-blob-type": "BlockBlob", "Content-Type": "application/json"},
        )
    else:
        req = urllib.request.Request(
            SYNC_URL, data=body, method="POST", headers={"Content-Type": "application/json"}
        )
    with urllib.request.urlopen(req, timeout=SYNC_TIMEOUT) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status}")


def prune():
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=KEEP_SYNCED_HOURS)).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")
    with db() as c:
        c.execute("DELETE FROM readings WHERE synced_at IS NOT NULL AND synced_at < ?", (cutoff,))


def sync_loop():
    backoff = SYNC_INTERVAL
    while not stop.is_set():
        with db() as c:
            rows = c.execute(
                "SELECT id, body FROM readings WHERE synced_at IS NULL ORDER BY ts LIMIT ?", (BATCH_SIZE,)
            ).fetchall()
        if rows:
            try:
                send([json.loads(b) for _, b in rows])
            except Exception as e:  # link down, timeout, HTTP error: keep it queued
                set_state(link="DOWN", last_error=redact(f"{type(e).__name__}: {e}"))
                log_status()
                stop.wait(backoff)
                backoff = min(backoff * 2, MAX_BACKOFF)
                continue
            stamp = now()
            with db() as c:
                c.executemany("UPDATE readings SET synced_at = ? WHERE id = ?", [(stamp, rid) for rid, _ in rows])
                bump(c, "synced", len(rows))
            set_state(link="UP", last_sync=stamp, last_error=None)
            backoff = SYNC_INTERVAL
            log_status(sent=len(rows))
            if len(rows) == BATCH_SIZE:
                continue  # still a backlog: send the next batch straight away
        else:
            log_status()
        prune()
        stop.wait(SYNC_INTERVAL)


# ----------------------------------------------------------------- status
def status():
    with db() as c:
        queued = c.execute("SELECT COUNT(*) FROM readings WHERE synced_at IS NULL").fetchone()[0]
        oldest = c.execute("SELECT MIN(ts) FROM readings WHERE synced_at IS NULL").fetchone()[0]
        counters = dict(c.execute("SELECT name, value FROM counters").fetchall())
    with state_lock:
        s = dict(state)
    return {
        "site": SITE_ID,
        "link": s["link"],
        "queued": queued,
        "oldest_queued": oldest,
        "collected_total": counters.get("collected", 0),
        "synced_total": counters.get("synced", 0),
        "last_sync": s["last_sync"],
        "last_error": s["last_error"],
        "sync_mode": SYNC_MODE,
        "started": s["started"],
    }


def log_status(sent=0):
    s = status()
    line = f"{now()} [sync] site={SITE_ID} link={s['link']} queued={s['queued']} synced_total={s['synced_total']}"
    if sent:
        line += f" sent={sent}"
    if s["link"] == "DOWN" and s["last_error"]:
        line += f' error="{s["last_error"]}"'
    print(line, flush=True)


# -------------------------------------------------------------- dashboard
PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta http-equiv="refresh" content="2"><title>{site} edge collector</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;background:#f6f8fa;color:#1f2328}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap}}
.card{{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:1rem 1.5rem;min-width:9rem}}
.big{{font-size:3rem;font-weight:700}} .label{{color:#59636e;font-size:.9rem}}
.link{{color:#fff;background:{color};padding:.2rem .7rem;border-radius:1rem;font-weight:700}}
table{{border-collapse:collapse;margin-top:1.5rem;background:#fff}}
td,th{{border:1px solid #d0d7de;padding:.3rem .8rem;text-align:left}}
</style></head><body>
<h1>{site} edge collector <span class="link">{link}</span></h1>
<div class="cards">
 <div class="card"><div class="label">Queued (waiting for link)</div><div class="big">{queued}</div></div>
 <div class="card"><div class="label">Collected</div><div class="big">{collected}</div></div>
 <div class="card"><div class="label">Synced to HQ</div><div class="big">{synced}</div></div>
</div>
<p>Last sync: {last_sync} &middot; Oldest queued: {oldest}<br>{error}</p>
<table><tr><th>Time (UTC)</th><th>Temp (&deg;C)</th><th>State</th></tr>{rows}</table>
</body></html>"""


def render():
    s = status()
    with db() as c:
        recent = c.execute("SELECT body, synced_at FROM readings ORDER BY ts DESC LIMIT 10").fetchall()
    rows = "".join(
        f"<tr><td>{html.escape(r['ts'])}</td><td>{r['temp_c']}</td>"
        f"<td>{'synced' if synced else '<b>queued</b>'}</td></tr>"
        for r, synced in ((json.loads(b), sa) for b, sa in recent)
    )
    return PAGE.format(
        site=html.escape(SITE_ID),
        link=html.escape(s["link"]),
        color={"UP": "#1a7f37", "DOWN": "#cf222e"}.get(s["link"], "#6e7781"),
        queued=s["queued"],
        collected=s["collected_total"],
        synced=s["synced_total"],
        last_sync=html.escape(s["last_sync"] or "never"),
        oldest=html.escape(s["oldest_queued"] or "none"),
        error=("Last error: " + html.escape(s["last_error"])) if s["last_error"] else "",
        rows=rows,
    )


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, "text/plain", b"ok")
        elif self.path == "/api/status":
            self._send(200, "application/json", json.dumps(status()).encode())
        elif self.path == "/":
            self._send(200, "text/html; charset=utf-8", render().encode())
        else:
            self._send(404, "text/plain", b"not found")

    def _send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep probe and dashboard hits out of the logs
        pass


def main():
    init_db()
    print(f"{now()} [start] site={SITE_ID} mode={SYNC_MODE} collect_every={COLLECT_INTERVAL}s port={PORT}", flush=True)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    for target in (collect_loop, sync_loop, server.serve_forever):
        threading.Thread(target=target, daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    while not stop.wait(1):
        pass
    server.shutdown()
    print(f"{now()} [stop] queued readings stay on disk until the next start", flush=True)


if __name__ == "__main__":
    main()
