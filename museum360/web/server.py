"""Local web server for MUSEUM 360 (Python standard library only).

The browser page talks to this server with two calls:
    GET  /api/state          -> everything the pages need, read from the data structures
    POST /api/action         -> {"op": "...", "args": {...}} runs one service operation
    GET  /api/search?kind=artifacts|stories&q=text  -> linear search on the linked list

All data-structure work happens in MuseumSystem (same code as before); this file
only turns HTTP requests into service calls and service results into JSON.
"""

import json
import mimetypes
import os
import threading
import webbrowser
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

from ..hieroglyph import inference
from ..hieroglyph.image import MAX_BYTES
from ..models import LOC_GALLERY, LOC_STORAGE

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
ASSETS = os.path.join(ROOT, "assets")


# ---------------------------------------------------------------------------
# State: read every structure into plain JSON for the page
# ---------------------------------------------------------------------------
def artifact_json(system, a):
    d = a.to_dict()
    d["location_label"] = system.artifacts.location_label(a)
    d["stories"] = system.time_capsule.for_artifact(a.id).size()
    return d


def build_state(system):
    s = system
    g = s.galleries
    halls = []
    for i, gallery in g.all():
        cells = []
        for r, c, aid in g.grid(i):                      # 2D array, row by row
            cells.append({"row": r, "col": c, "code": g.position_label(r, c),
                          "artifact": aid})
        halls.append({"index": i, "name": gallery.name, "theme": gallery.theme,
                      "rows": gallery.rows, "cols": gallery.cols,
                      "used": g.count_artifacts_in(i), "capacity": gallery.capacity,
                      "cells": cells})
    st = s.storage
    shelves = [{"index": i, "code": st.slot_code(i), "artifact": aid}
               for i, aid in st.cells()]
    labels, counts = s.visitors.weekly_trend()
    today = datetime.now().strftime("%Y-%m-%d")
    admitted_today = [v.to_dict() for v in s.visitors.admitted()
                      if v.admitted_at.startswith(today)]
    admitted_today.reverse()                             # newest first for reading
    cells, front, rear = s.tours.slots()
    completed = [r.to_dict() for r in s.restoration.completed()]
    completed.reverse()
    return {
        "stats": s.stats(),
        "artifacts": [artifact_json(s, a) for a in s.artifacts.all()],
        "galleries": {"max": g.max_halls(), "halls": halls},
        "storage": {"capacity": st.capacity(), "used": st.used(), "shelves": shelves},
        "visitors": {
            "line": [v.to_dict() for v in s.visitors.waiting()],
            "admitted_today": admitted_today,
            "admitted_total": s.visitors.admitted_count(),
            "trend": {"labels": labels, "values": [counts.get(i) for i in range(7)]},
        },
        "tours": {
            "capacity": s.tours.capacity(), "size": s.tours.size(),
            "front": front, "rear": rear,
            "slots": [None if t is None else t.to_dict() for t in cells],
            "order": [t.to_dict() for t in s.tours.all()],
        },
        "restoration": {
            "pending": [r.to_dict() for r in s.restoration.pending()],
            "active": [r.to_dict() for r in s.restoration.active()],
            "completed": completed,
        },
        "stories": [e.to_dict() for e in s.time_capsule.all()],
        "events": [e.to_dict() for e in s.events.all()],
        "history": [a.to_dict() for a in s.history],          # top of stack first
        "can_undo": s.can_undo(),
    }


# ---------------------------------------------------------------------------
# Actions: one entry per button in the page
# ---------------------------------------------------------------------------
def _int(value):
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError("Expected a whole number")
    return int(value)


# API boundary: UI form fields are strings; numeric selectors may also be integers.
INTEGER_FIELDS = {"gallery", "row", "col", "slot", "index", "rows", "cols"}
MAX_ACTION_BYTES = 64 * 1024


def validate_args(args):
    if not isinstance(args, dict):
        raise ValueError("args must be an object")
    for key, value in args.items():
        if key in INTEGER_FIELDS:
            _int(value)
        elif not isinstance(value, str):
            raise ValueError(f"{key} must be text")
        elif len(value) > 10000:
            raise ValueError(f"{key} is too long")
    if args.get("image"):
        name = args["image"]
        if (name != os.path.basename(name) or "/" in name or "\\" in name
                or os.path.splitext(name)[1].lower() not in (".jpg", ".jpeg", ".png")
                or not os.path.isfile(os.path.join(ASSETS, "images", name))):
            raise ValueError("Choose an existing museum image")


def run_action(system, op, a):
    validate_args(a)
    s = system
    actions = {
        "artifact.add": lambda: s.artifacts.add(
            a.get("name", ""), a.get("era", ""), a.get("category", ""),
            a.get("material", ""), a.get("description", ""), a.get("image", ""),
            location=LOC_GALLERY if a.get("gallery") not in (None, "") else LOC_STORAGE,
            gallery_index=_int(a.get("gallery"))),
        "artifact.update": lambda: s.artifacts.update(
            a["id"], **{k: a[k] for k in
                        ("name", "era", "category", "material", "description", "image") if k in a}),
        "artifact.delete": lambda: s.artifacts.delete(a["id"]),
        "artifact.to_gallery": lambda: s.artifacts.move_to_gallery(
            a["id"], _int(a.get("gallery")), _int(a.get("row")), _int(a.get("col"))),
        "artifact.to_storage": lambda: s.artifacts.move_to_storage(
            a["id"], _int(a.get("slot"))),
        "gallery.add": lambda: s.galleries.add(
            a.get("name", ""), a.get("theme", ""), _int(a.get("rows")), _int(a.get("cols"))),
        "gallery.update": lambda: s.galleries.update(
            _int(a["index"]), a.get("name", ""), a.get("theme", ""),
            _int(a.get("rows")), _int(a.get("cols"))),
        "gallery.remove": lambda: s.galleries.remove(_int(a["index"])),
        "visitor.register": lambda: s.visitors.register(
            a.get("name", ""), a.get("ticket", ""), a.get("phone", "")),
        "visitor.admit": s.visitors.admit_next,
        "tour.add": lambda: s.tours.add(a.get("name", ""), a.get("time", ""), a.get("guide", "")),
        "tour.run": s.tours.run_next,
        "restoration.submit": lambda: s.restoration.submit(a.get("artifact", ""),
                                                           a.get("issue", "")),
        "restoration.start": s.restoration.start_next,
        "restoration.complete": lambda: s.restoration.complete(a["id"]),
        "story.add": lambda: s.time_capsule.add(
            a.get("title", ""), a.get("story", ""), a.get("author", ""),
            a.get("artifact") or None),
        "story.delete": lambda: s.time_capsule.delete(a["id"]),
        "undo": s.undo,
    }
    if op not in actions:
        raise ValueError(f"Unknown action: {op}")
    if op == "undo":
        action = s.undo()
        return f"Undone: {action.description}"
    actions[op]()
    return s.history.peek().description


def search(system, kind, text):
    """Linear search on the linked lists (LinkedList.filter)."""
    if kind not in ("stories", "artifacts"):
        raise ValueError("Unknown search kind")
    if kind == "stories":
        return [e.id for e in system.time_capsule.search(text)]
    return [a.id for a in system.artifacts.search(text)]


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".jpg": "image/jpeg", ".png": "image/png",
         ".ttf": "font/ttf", ".svg": "image/svg+xml"}


def make_handler(system, lock):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):          # keep the console quiet
            pass

        protocol_version = "HTTP/1.1"          # keep-alive: one connection for all files

        def _send(self, code, body, ctype="application/json; charset=utf-8", cache="no-store"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            if self.close_connection:
                self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)

        def _file(self, folder, rel):
            base = os.path.realpath(folder)
            if "\x00" in unquote(rel):
                return self._send(404, {"error": "not found"})
            path = os.path.realpath(os.path.join(base, unquote(rel)))
            try:
                contained = os.path.commonpath([base, path]) == base
            except ValueError:
                contained = False
            if not contained or not os.path.isfile(path):
                return self._send(404, {"error": "not found"})
            ext = os.path.splitext(path)[1].lower()
            # fixed types: the Windows registry can report wrong ones for .js/.css
            ctype = TYPES.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"
            # images and fonts never change while running -> let the browser keep them;
            # html/css/js are re-checked so an update shows up on refresh
            cache = "max-age=86400" if folder == ASSETS else "no-cache"
            with open(path, "rb") as f:
                self._send(200, f.read(), ctype, cache)

        def _local_request(self):
            # Loopback binding alone does not prevent DNS rebinding or a hostile
            # website from sending a browser POST to this local service.
            host = self.headers.get("Host", "")
            allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            origin = self.headers.get("Origin")
            if (host not in allowed or (origin and origin != "http://" + host)
                    or self.headers.get("Sec-Fetch-Site") == "cross-site"):
                self.close_connection = True
                self._send(403, {"error": "Only requests from the local museum app are allowed."})
                return False
            return True

        def _read_body(self, maximum):
            # Refuse chunked/invalid sizes and close whenever bytes are left unread.
            raw = self.headers.get("Content-Length", "")
            if self.headers.get("Transfer-Encoding") or not raw.isascii() or not raw.isdigit() or len(raw) > 10:
                self.close_connection = True
                self._send(400, {"error": "A valid Content-Length is required."})
                return None
            length = int(raw)
            if not 0 < length <= maximum:
                self.close_connection = True
                self._send(413 if length else 400, {"error": "Request is empty or too large."})
                return None
            data = self.rfile.read(length)
            if len(data) != length:
                self.close_connection = True
                self._send(400, {"error": "Incomplete request body."})
                return None
            return data

        def setup(self):
            super().setup()
            self.connection.settimeout(30)

        def do_GET(self):
            if not self._local_request():
                return
            url = urlparse(self.path)
            if url.path == "/api/hieroglyph/status":
                return self._send(200, inference.status())
            if url.path == "/api/state":
                with lock:
                    return self._send(200, build_state(system))
            if url.path == "/api/search":
                q = parse_qs(url.query)
                with lock:
                    try:
                        ids = search(system, q.get("kind", ["artifacts"])[0], q.get("q", [""])[0])
                    except ValueError as e:
                        return self._send(400, {"error": str(e)})
                    return self._send(200, {"ids": ids})
            if url.path.startswith("/assets/"):
                return self._file(ASSETS, url.path[len("/assets/"):])
            rel = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
            return self._file(STATIC, rel)

        def _analyze(self):
            """Body = raw image bytes. Runs outside the museum data lock."""
            q = parse_qs(urlparse(self.path).query, keep_blank_values=True)
            data = self._read_body(MAX_BYTES)
            if data is None:
                return
            try:
                return self._send(200, inference.analyze(
                    data, q.get("layout", ["rows"])[0], q.get("direction", ["rtl"])[0],
                    q.get("enhancement", ["none"])[0]))
            except inference.NotReady as e:
                return self._send(503, {"error": str(e)})
            except ValueError as e:
                return self._send(400, {"error": str(e)})
            except Exception as e:
                print("Hieroglyph AI error:", repr(e))
                return self._send(500, {"error": "Analysis failed. See the console window."})

        def do_POST(self):
            if not self._local_request():
                return
            if urlparse(self.path).path == "/api/hieroglyph/analyze":
                return self._analyze()
            endpoint = urlparse(self.path).path
            if endpoint not in ("/api/action", "/api/hieroglyph/lookup", "/api/hieroglyph/order"):
                self.close_connection = True
                return self._send(404, {"error": "not found"})
            if self.headers.get_content_type() != "application/json":
                self.close_connection = True
                return self._send(415, {"ok": False, "error": "Expected application/json"})
            data = self._read_body(256 * 1024 if endpoint == "/api/hieroglyph/order" else MAX_ACTION_BYTES)
            if data is None:
                return
            try:
                body = json.loads(data)
                if endpoint != "/api/action" and isinstance(body, dict):
                    try:
                        result = (inference.import_boxes(body) if endpoint.endswith("/order")
                                  else inference.manual_lookup(body.get("sequence")))
                    except ValueError as exc:
                        return self._send(400, {"error": str(exc)})
                    return self._send(200, result)
                if not isinstance(body, dict) or not isinstance(body.get("op"), str):
                    raise ValueError()
                if not isinstance(body.get("args", {}), dict):
                    raise ValueError()
            except (ValueError, UnicodeError, RecursionError):
                return self._send(400, {"ok": False, "error": "Bad request"})
            with lock:
                try:
                    message = run_action(system, body["op"], body.get("args", {}))
                except (ValueError, KeyError, TypeError, IndexError, OverflowError) as e:
                    return self._send(400, {"ok": False, "error": str(e).strip("'"),
                                            "state": build_state(system)})
                except OSError as e:
                    print("Museum save error:", repr(e))
                    # Reload the last persisted state if possible; never report success.
                    try:
                        system.load()
                    except Exception:
                        return self._send(500, {"ok": False, "error": "Save failed. Stop the server and check the data file."})
                    return self._send(500, {"ok": False, "error": "Save failed; last saved state restored.",
                                            "state": build_state(system)})
                return self._send(200, {"ok": True, "message": message,
                                        "state": build_state(system)})
    return Handler


def serve(system, port=8360, open_browser=True):
    """Start the server; if the port is busy, try the next ones."""
    lock = threading.Lock()                 # one request changes the data at a time
    for p in range(port, port + 20):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), make_handler(system, lock))
            break
        except OSError:
            continue
    else:
        raise SystemExit(f"No free port found between {port} and {port + 19}")
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"MUSEUM 360 is running at {url}", flush=True)
    print("Keep this window open while you use the app. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return httpd
