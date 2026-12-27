"""Fetch, slim and cache WFCD/warframe-items data + main item images.

Only masterable items are kept. Components / resources are resolved into each item record
so the website never needs the multi-MB raw files. Images: only each item's own picture.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMG_DIR = DATA / "img"
ITEMS_PATH = DATA / "items.json"
META_PATH = DATA / "meta.json"

REPO = "WFCD/warframe-items"
RAW = f"https://raw.githubusercontent.com/{REPO}/master/data"
ITEM_FILES = ["Warframes", "Primary", "Secondary", "Melee", "Arch-Gun", "Arch-Melee",
              "Archwing", "Pets", "Sentinels", "SentinelWeapons", "Misc"]
LOOKUP_FILES = ["Components", "Resources"]  # + every item file (Misc holds most resources)
OUTPUT_DIR = ROOT / "output"
UA = {"User-Agent": "warframe-inventory-local"}
RELIC_LOC_RE = re.compile(r"^([A-Za-z]+\s+\S+)\s+Relic\b", re.I)  # any era: Lith…Axi, Requiem, Vanguard


def item_key(name: str) -> str:
    """Key shared with scanner output (uppercase, single spaces)."""
    return re.sub(r"\s+", " ", name).strip().upper()


def atomic_write(path: Path, data: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data.encode() if isinstance(data, str) else data)
    os.replace(tmp, path)


def _get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _get_json(url: str):
    return json.loads(_get(url))


class Progress:
    """Thread-safe refresh progress, polled by the web UI."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {"running": False, "step": "idle", "done": 0, "total": 0,
                      "errors": [], "finished_at": None, "message": ""}

    def update(self, **kw):
        with self.lock:
            self.state.update(kw)

    def snapshot(self) -> dict:
        with self.lock:
            return json.loads(json.dumps(self.state))


def pretty_unique(uniq: str | None) -> str:
    """'/Lotus/Types/Items/MiscItems/OrokinCell' -> 'Orokin Cell' (fallback only)."""
    last = (uniq or "?").rstrip("/").split("/")[-1]
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", last)


REFINEMENT_RANK = {"": 0, "exceptional": 1, "flawless": 2, "radiant": 3}
# warframe-items labels every non-rare relic reward "Uncommon"; the chance tells the real tier
RELIC_TIERS = {  # refinement rank -> (common %, uncommon %, rare %)
    0: (25.33, 11, 2), 1: (23.33, 13, 4), 2: (20, 17, 6), 3: (16.67, 20, 10),
}


def relic_rarity(chance, rank: int, fallback):
    tiers = RELIC_TIERS.get(rank)
    if chance is None or not tiers:
        return fallback
    diffs = [abs(chance - t) for t in tiers]
    best = min(range(3), key=diffs.__getitem__)
    return ("Common", "Uncommon", "Rare")[best] if diffs[best] < 0.5 else fallback


def _slim_drops(drops, relic_vaulted: dict[str, bool]) -> list[dict]:
    out = []
    relics: dict[str, tuple[int, dict]] = {}  # base relic -> (refinement rank, record)
    for d in drops or []:
        loc = d.get("location") or ""
        rec = {"location": loc, "chance": d.get("chance"), "rarity": d.get("rarity")}
        m = RELIC_LOC_RE.match(loc)
        if not m:
            out.append(rec)
            continue
        v = relic_vaulted.get(m.group(1).lower())
        if v is not None:
            rec["relicVaulted"] = v
        # only the base (intact) relic matters; refined variants are the same relic
        ref = re.search(r"\((\w+)\)\s*$", loc)
        rank = REFINEMENT_RANK.get(ref.group(1).lower(), 9) if ref else 0
        rec["rarity"] = relic_rarity(rec["chance"], rank, rec["rarity"])
        base = m.group(1).lower()
        if base not in relics or rank < relics[base][0]:
            relics[base] = (rank, rec)
    out += [rec for _, rec in relics.values()]
    # available relics first, then by chance
    out.sort(key=lambda r: (r.get("relicVaulted", False), -(r["chance"] or 0)))
    return out


def scanned_keys() -> set[str]:
    keys: set[str] = set()
    for f in OUTPUT_DIR.glob("*.json"):
        try:
            keys |= {item_key(n) for n in json.loads(f.read_text())}
        except (OSError, ValueError):
            pass
    return keys


def build_items(progress: Progress) -> tuple[list[dict], dict]:
    progress.update(step="Downloading relic list", done=0, total=0)
    relic_vaulted: dict[str, bool] = {}
    for r in _get_json(f"{RAW}/json/Relics.json"):
        m = re.match(r"^([A-Za-z]+\s+\S+)\s+(?:Intact|Exceptional|Flawless|Radiant)\s*$", r.get("name", ""), re.I)
        if m and r.get("vaulted") is not None:
            k = m.group(1).lower()
            # a relic counts as available if any refinement is unvaulted
            relic_vaulted[k] = relic_vaulted.get(k, True) and bool(r["vaulted"])

    lookup: dict[str, dict] = {}
    for f in LOOKUP_FILES:
        progress.update(step=f"Downloading {f}")
        for c in _get_json(f"{RAW}/json/{f}.json"):
            lookup[c["uniqueName"]] = c

    # masterable items, plus anything the scanner saw that the data doesn't flag masterable (amps…)
    scanned = scanned_keys()
    raw_items: list[dict] = []
    for i, f in enumerate(ITEM_FILES):
        progress.update(step=f"Downloading {f}", done=i, total=len(ITEM_FILES))
        for x in _get_json(f"{RAW}/json/{f}.json"):
            lookup.setdefault(x["uniqueName"], x)
            if x.get("masterable") or item_key(x.get("name", "")) in scanned:
                raw_items.append(x)
    item_cats = {x["uniqueName"] for x in raw_items}

    items: dict[str, dict] = {}
    for x in raw_items:
        key = item_key(x["name"])
        comps = []
        for c in x.get("components") or []:
            uniq = c.get("uniqueName")
            ref = lookup.get(uniq) or c
            name = ref.get("name") or c.get("name") or pretty_unique(uniq)
            if uniq in item_cats or (ref.get("masterable") and ref.get("category") != "Components"):
                kind = "item"        # another weapon/frame used in the recipe
            elif ref.get("category") == "Components" or "/Recipes/" in (uniq or ""):
                kind = "part"
            else:
                kind = "resource"
            comps.append({
                "id": uniq or name,
                "name": name,
                "kind": kind,
                "itemKey": item_key(name) if kind == "item" else None,
                "count": c.get("itemCount", 1),
                "ducats": ref.get("ducats"),
                "tradable": ref.get("tradable"),
                "drops": _slim_drops(ref.get("drops") or c.get("drops"), relic_vaulted) if kind == "part" else [],
            })
        merged: dict[str, dict] = {}
        for c in comps:  # same part listed twice (e.g. 2x Bronco) -> one entry with summed count
            if c["id"] in merged:
                merged[c["id"]]["count"] += c["count"]
            else:
                merged[c["id"]] = c
        comps = list(merged.values())
        # blueprint first, then parts, items, resources
        order = {"part": 0, "item": 1, "resource": 2}
        comps.sort(key=lambda c: (order[c["kind"]], c["name"] != "Blueprint", c["name"]))
        rec = {
            "key": key,
            "name": x["name"],
            "category": x.get("category"),
            "type": x.get("type"),
            "image": x.get("imageName"),
            "mr": x.get("masteryReq") or 0,
            "prime": bool(x.get("isPrime")),
            "vaulted": bool(x.get("vaulted")),
            "wiki": x.get("wikiaUrl"),
            "description": x.get("description"),
            "buildPrice": x.get("buildPrice"),
            "buildTime": x.get("buildTime"),
            "marketCost": x.get("marketCost"),
            "bpCost": x.get("bpCost"),
            "released": x.get("releaseDate"),
            "tradable": x.get("tradable"),
            "drops": _slim_drops(x.get("drops"), relic_vaulted),
            "components": comps,
        }
        # duplicates (same display name in two files): keep the richer record
        if key not in items or len(comps) > len(items[key]["components"]):
            items[key] = rec
    return sorted(items.values(), key=lambda r: r["key"]), relic_vaulted


def download_images(items: list[dict], progress: Progress, force: bool = False) -> list[str]:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    wanted = sorted({i["image"] for i in items if i.get("image")})
    todo = [n for n in wanted if force or not (IMG_DIR / n).exists()]
    errors: list[str] = []
    progress.update(step="Downloading images", done=0, total=len(todo))

    def fetch(name: str):
        safe = Path(name).name
        atomic_write(IMG_DIR / safe, _get(f"{RAW}/img/{urllib.request.quote(name)}", timeout=60))

    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch, n): n for n in todo}
        for f in as_completed(futs):
            done += 1
            if f.exception():
                errors.append(f"{futs[f]}: {f.exception()}")
            progress.update(done=done)
    return errors


def refresh(progress: Progress, force_images: bool = False) -> None:
    """Full refresh; safe to run in a background thread."""
    progress.update(running=True, step="Starting", errors=[], message="", done=0, total=0)
    try:
        sha = None
        try:
            sha = _get_json(f"https://api.github.com/repos/{REPO}/commits/master").get("sha")
        except Exception:  # noqa: BLE001 - rate limit etc. is not fatal
            pass
        items, relics = build_items(progress)
        progress.update(step="Saving")
        atomic_write(ITEMS_PATH, json.dumps(items, separators=(",", ":")))
        errors = download_images(items, progress, force_images)
        meta = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "source": REPO, "commit": sha,
                "items": len(items), "relics": len(relics), "image_errors": len(errors)}
        atomic_write(META_PATH, json.dumps(meta, indent=2))
        progress.update(step="Done", errors=errors[:50],
                        message=f"{len(items)} items, {len(errors)} image errors")
    except Exception as e:  # noqa: BLE001
        progress.update(step="Failed", message=str(e), errors=[str(e)])
    finally:
        progress.update(running=False, finished_at=time.strftime("%Y-%m-%dT%H:%M:%S"))


if __name__ == "__main__":
    p = Progress()
    stop = threading.Event()

    def report():
        while not stop.wait(2):
            s = p.snapshot()
            print(f"  {s['step']} {s['done']}/{s['total']}", flush=True)

    threading.Thread(target=report, daemon=True).start()
    refresh(p)
    stop.set()
    print(p.snapshot())
