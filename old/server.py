#!/usr/bin/env python3
"""Local Warframe inventory website.

    python server.py            -> http://127.0.0.1:8765

Serves web/ (UI), data/img (item pictures), data/uploads (build screenshots) and a small JSON API.
User state lives in data/inventory.json; item data in data/items.json (see wfdata.py).
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import secrets
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import wfdata
from wfdata import DATA, ITEMS_PATH, META_PATH, atomic_write, item_key

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
UPLOADS = DATA / "uploads"
INVENTORY_PATH = DATA / "inventory.json"
SCAN_FILES = {"done": "done.json", "unfinished": "unfinished.json", "not_owned": "not_owned.json"}

STATUSES = {"done", "unfinished", "not_owned", "unknown"}
IMAGE_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}
MAX_UPLOAD = 20 * 1024 * 1024
STATIC = {"/img/": DATA / "img", "/uploads/": UPLOADS}

lock = threading.RLock()
progress = wfdata.Progress()
_items_cache: dict = {"mtime": None, "items": []}


# --------------------------------------------------------------------------- #
# Storage
# --------------------------------------------------------------------------- #
PRIME_PATH = ROOT / "output" / "prime_parts.json"


def patch_prime_parts(body: dict) -> dict:
    """Set part counts in the prime parts scan, e.g. after selling a set: {"parts": {NAME: count}}.
    A count of 0 removes the part. The next prime_scanner.py run overwrites the file anyway."""
    changes = body.get("parts")
    if not isinstance(changes, dict):
        raise ValueError("parts must be an object")
    with lock:
        data = load_json(PRIME_PATH, None)
        if not isinstance(data, dict):
            raise ValueError("no prime parts scan yet")
        parts = data.setdefault("parts", {})
        for name, n in changes.items():
            if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 9999:
                raise ValueError(f"bad count for {name}")
            name = str(name).upper()
            if n:
                parts[name] = n
            else:
                parts.pop(name, None)
        data["parts"] = dict(sorted(parts.items()))
        data["edited_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        atomic_write(PRIME_PATH, json.dumps(data, indent=1) + "\n")
        return data


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def load_items() -> list[dict]:
    try:
        mtime = ITEMS_PATH.stat().st_mtime
    except OSError:
        return []
    if _items_cache["mtime"] != mtime:
        _items_cache.update(mtime=mtime, items=load_json(ITEMS_PATH, []))
    return _items_cache["items"]


def load_inventory() -> dict:
    inv = load_json(INVENTORY_PATH, {})
    for e in inv.values():
        migrate_entry(e)
    return inv


BUILD_TAGS = ("sp", "icebind", "levelcap")


def new_build(name: str = "Build") -> dict:
    return {"id": secrets.token_hex(4), "name": name, "notes": "", "tags": {t: False for t in BUILD_TAGS},
            "links": [], "screenshots": [], "linked": []}


def migrate_entry(e: dict) -> None:
    """Old format had links/screenshots directly on the item -> move them into a first build."""
    if "builds" in e:
        return
    e["builds"] = []
    if e.get("links") or e.get("screenshots"):
        b = new_build("Build 1")
        b["links"], b["screenshots"] = e.get("links", []), e.get("screenshots", [])
        e["builds"].append(b)
    e.pop("links", None)
    e.pop("screenshots", None)


def clean_links(raw) -> list[dict]:
    links = []
    for ln in raw or []:
        url = str(ln.get("url", "")).strip()
        if not re.match(r"^https?://", url, re.I):
            raise ValueError(f"invalid link: {url!r}")
        links.append({"url": url[:2000], "label": str(ln.get("label", ""))[:200]})
    return links


def find_build(e: dict, build_id: str) -> dict:
    for b in e.get("builds", []):
        if b["id"] == build_id:
            return b
    raise KeyError(build_id)


def remove_upload(rel: str) -> None:
    path = (UPLOADS / rel).resolve()
    if path.is_relative_to(UPLOADS.resolve()) and path.is_file():
        path.unlink()


def save_inventory(inv: dict) -> None:
    atomic_write(INVENTORY_PATH, json.dumps(inv, indent=1, sort_keys=True))


def blank_entry() -> dict:
    return {"status": "unknown", "notes": "", "wishlist": False, "priority": 0, "planned": False,
            "parts": {}, "builds": [], "updated": None}


def slug(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", key).strip("_").lower() or "item"


def drop_wish_if_owned(e: dict) -> None:
    """Owning an item (done / unfinished) takes it off the wishlist and clears its priority."""
    if e.get("status") in ("done", "unfinished"):
        e["wishlist"] = False
        e["priority"] = 0


def import_scan() -> dict:
    """Scan status wins; notes / parts / builds are kept (wishlist is cleared for owned items)."""
    out_dir = ROOT / "output"
    scanned: dict[str, str] = {}
    for status, fname in SCAN_FILES.items():
        for name in load_json(out_dir / fname, []):
            scanned[item_key(name)] = status
    if not scanned:
        return {"ok": False, "error": "no scanner output found in output/"}
    with lock:
        inv = load_inventory()
        new, changed = [], []
        for key, status in scanned.items():
            entry = inv.get(key)
            if entry is None:
                entry = inv[key] = blank_entry()
                new.append(key)
            if entry.get("status") != status:
                if key not in new:
                    changed.append({"key": key, "from": entry.get("status"), "to": status})
                entry["status"] = status
                drop_wish_if_owned(entry)
                entry["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save_inventory(inv)
    known = {i["key"] for i in load_items()}
    counts: dict[str, int] = {}
    for s in scanned.values():
        counts[s] = counts.get(s, 0) + 1
    return {"ok": True, "scanned": len(scanned), "counts": counts, "new": len(new),
            "changed": changed, "not_in_scan": len(known - set(scanned)),
            "unknown_names": sorted(set(scanned) - known)}


def patch_entry(key: str, body: dict) -> dict:
    with lock:
        inv = load_inventory()
        e = inv.setdefault(key, blank_entry())
        if "status" in body:
            if body["status"] not in STATUSES:
                raise ValueError("bad status")
            if body["status"] != e.get("status"):
                e["status"] = body["status"]
                drop_wish_if_owned(e)
        if "notes" in body:
            e["notes"] = str(body["notes"])[:50000]
        if "wishlist" in body:
            e["wishlist"] = bool(body["wishlist"])
        if "planned" in body:
            e["planned"] = bool(body["planned"])
        if "priority" in body:
            e["priority"] = max(0, min(3, int(body["priority"])))
        if "parts" in body:
            if not isinstance(body["parts"], dict):
                raise ValueError("parts must be an object")
            # true = fully owned; an int = how many of a multi-count part are owned
            parts = {}
            for k, v in body["parts"].items():
                if v is True:
                    parts[str(k)] = True
                elif isinstance(v, int) and not isinstance(v, bool) and v > 0:
                    parts[str(k)] = min(v, 99)
            e["parts"] = parts
        if "builds" in body:
            # whole list is sent; screenshots stay server-managed (kept by build id)
            if not isinstance(body["builds"], list):
                raise ValueError("builds must be a list")
            old = {b["id"]: b for b in e.get("builds", [])}
            builds = []
            for raw in body["builds"][:50]:
                bid = str(raw.get("id", ""))
                prev = old.get(bid)
                b = prev and dict(prev) or new_build()
                b["name"] = str(raw.get("name") or "Build")[:100]
                b["notes"] = str(raw.get("notes", ""))[:50000]
                tags = raw.get("tags") or {}
                b["tags"] = {t: bool(tags.get(t)) for t in BUILD_TAGS}
                b["links"] = clean_links(raw.get("links"))
                b["linked"] = [{"key": str(x.get("key", ""))[:200], "build": str(x.get("build", ""))[:40]}
                               for x in (raw.get("linked") or [])[:100] if x.get("key") and x.get("build")]
                b.setdefault("screenshots", [])
                builds.append(b)
            kept = {b["id"] for b in builds}
            for bid, b in old.items():
                if bid not in kept:
                    for rel in b.get("screenshots", []):
                        remove_upload(rel)
            e["builds"] = builds
        e["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save_inventory(inv)
        return e


def add_screenshot(key: str, build_id: str, data: bytes, ctype: str) -> dict:
    ext = IMAGE_TYPES.get(ctype.split(";")[0].strip().lower())
    if not ext:
        raise ValueError("only png / jpeg / webp / gif images are accepted")
    with lock:
        inv = load_inventory()
        e = inv.setdefault(key, blank_entry())
        b = find_build(e, build_id)
        folder = UPLOADS / slug(key)
        folder.mkdir(parents=True, exist_ok=True)
        fname = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}{ext}"
        atomic_write(folder / fname, data)
        b.setdefault("screenshots", []).append(f"{slug(key)}/{fname}")
        e["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save_inventory(inv)
        return e


def delete_screenshot(key: str, build_id: str, rel: str) -> dict:
    with lock:
        inv = load_inventory()
        e = inv.setdefault(key, blank_entry())
        b = find_build(e, build_id)
        if rel not in b.get("screenshots", []):
            raise KeyError(rel)
        b["screenshots"].remove(rel)
        remove_upload(rel)
        save_inventory(inv)
        return e


def start_refresh(force_images: bool = False) -> bool:
    if progress.snapshot()["running"]:
        return False
    progress.update(running=True, step="Starting")
    threading.Thread(target=wfdata.refresh, args=(progress, force_images), daemon=True).start()
    return True


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "WFInventory/1.0"

    def log_request(self, code="-", size="-"):  # quieter log: API calls and errors only
        if "/api/" in self.path or str(code)[:1] in ("4", "5"):
            super().log_request(code, size)

    # -- helpers
    def send_json(self, obj, status: int = 200):
        body = json.dumps(obj, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def error_json(self, status: int, msg: str):
        self.send_json({"ok": False, "error": msg}, status)

    def read_body(self, limit: int = 1024 * 1024) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            raise ValueError("request too large")
        return self.rfile.read(n) if n else b""

    def same_origin(self) -> bool:
        """Block cross-site writes (another web page posting to localhost)."""
        origin = self.headers.get("Origin")
        if not origin:
            return True
        host = self.headers.get("Host", "")
        return urllib.parse.urlparse(origin).netloc == host

    def send_file(self, path: Path):
        try:
            data = path.read_bytes()
        except OSError:
            return self.error_json(404, "not found")
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache" if path.suffix in (".html", ".js", ".css") else "max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    def static(self, path: str):
        if path == "/":
            return self.send_file(WEB / "index.html")
        for prefix, base in STATIC.items():
            if path.startswith(prefix):
                break
        else:
            prefix, base = "/", WEB
        target = (base / urllib.parse.unquote(path[len(prefix):])).resolve()
        if not target.is_relative_to(base.resolve()) or not target.is_file():
            return self.error_json(404, "not found")
        self.send_file(target)

    def route(self) -> tuple[str, list[str]]:
        path = urllib.parse.urlparse(self.path).path
        parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
        return path, parts

    # -- verbs
    def do_GET(self):
        path, parts = self.route()
        if path == "/api/items":
            return self.send_json({"items": load_items(), "inventory": load_inventory(),
                                   "meta": load_json(META_PATH, {}), "refresh": progress.snapshot(),
                                   "primeParts": load_json(PRIME_PATH, None)})
        if path == "/api/refresh":
            return self.send_json(progress.snapshot())
        if path.startswith("/api/"):
            return self.error_json(404, "unknown endpoint")
        self.static(path)

    def do_POST(self):
        path, parts = self.route()
        if not self.same_origin():
            return self.error_json(403, "cross-origin request refused")
        try:
            if path == "/api/import-scan":
                return self.send_json(import_scan())
            if path == "/api/refresh":
                body = json.loads(self.read_body() or b"{}")
                started = start_refresh(bool(body.get("forceImages")))
                return self.send_json({"ok": True, "started": started, **progress.snapshot()})
            # /api/inventory/<key>/builds/<id>/screenshots
            if len(parts) == 6 and parts[:2] == ["api", "inventory"] and parts[3] == "builds" and parts[5] == "screenshots":
                data = self.read_body(MAX_UPLOAD)
                entry = add_screenshot(parts[2], parts[4], data, self.headers.get("Content-Type", ""))
                return self.send_json({"ok": True, "entry": entry})
        except ValueError as e:
            return self.error_json(400, str(e))
        except KeyError:
            return self.error_json(404, "build not found")
        self.error_json(404, "unknown endpoint")

    def do_PATCH(self):
        path, parts = self.route()
        if not self.same_origin():
            return self.error_json(403, "cross-origin request refused")
        if path == "/api/prime-parts":
            try:
                body = json.loads(self.read_body() or b"{}")
                return self.send_json({"ok": True, "primeParts": patch_prime_parts(body)})
            except (ValueError, TypeError) as e:
                return self.error_json(400, str(e))
        if len(parts) == 3 and parts[:2] == ["api", "inventory"]:
            try:
                body = json.loads(self.read_body() or b"{}")
                return self.send_json({"ok": True, "entry": patch_entry(parts[2], body)})
            except (ValueError, TypeError) as e:
                return self.error_json(400, str(e))
        self.error_json(404, "unknown endpoint")

    def do_DELETE(self):
        path, parts = self.route()
        if not self.same_origin():
            return self.error_json(403, "cross-origin request refused")
        # /api/inventory/<key>/builds/<id>/screenshots/<slug>/<file>
        if len(parts) >= 7 and parts[:2] == ["api", "inventory"] and parts[3] == "builds" and parts[5] == "screenshots":
            try:
                return self.send_json({"ok": True, "entry": delete_screenshot(parts[2], parts[4], "/".join(parts[6:]))})
            except KeyError:
                return self.error_json(404, "build or screenshot not found")
        self.error_json(404, "unknown endpoint")


def main():
    ap = argparse.ArgumentParser(description="Local Warframe inventory website")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="open the browser")
    args = ap.parse_args()

    if not ITEMS_PATH.exists():
        print("No item data cached yet - downloading in the background (see the page for progress).")
        start_refresh()
    if not INVENTORY_PATH.exists():
        res = import_scan()
        if res.get("ok"):
            print(f"Seeded inventory from scanner output: {res['counts']}")

    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Serving on {url}  (Ctrl+C to stop)")
    if args.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
