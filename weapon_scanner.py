#!/usr/bin/env python3
"""Warframe owned-weapons scanner (primary / secondary / melee only).

Screenshots a region of the Inventory > Weapons grid, reads every tile's
light-blue label ("Acceltra Prime [30]"), scrolls, and repeats until the list
stops moving. Then compares the weapons found with the ones marked "done" on
the website (data/inventory.json) and lists those that are marked done but not
in your inventory anymore (sold / used as crafting ingredient).

Writes output/weapons.json: {"scanned_at", "weapons": {NAME: rank}, "unmatched", "missing"}.

    python weapon_scanner.py              # scan, then compare
    python weapon_scanner.py --select     # re-select the capture region first
    python weapon_scanner.py --compare    # only compare the last scan again

Reuses capture / scrolling from scanner.py and the text detection from prime_scanner.py.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

import prime_scanner as ps
import scanner

ROOT = Path(__file__).resolve().parent
ITEMS_PATH = ROOT / "data" / "items.json"
INV_PATH = ROOT / "data" / "inventory.json"
OUT_PATH = ROOT / "output" / "weapons.json"
MATCH_MIN = 0.86
WEAPON_CATEGORIES = ("Primary", "Secondary", "Melee")
SKIP_TYPES = ("Zaw Component", "Kitgun Component", "Companion Weapon")   # built Zaws/Kitguns show their own custom name
RANK_RE = re.compile(r"\s*[\[(][^\[(]*$")   # "[30]", misread "[301", "(30", ... at the end
IGNORE = {"WEAPON SLOTS"}
NOT_IN_INVENTORY = {"SIROCCO"}   # Drifter sidearm, not an inventory weapon


def weapons() -> dict[str, dict]:
    """KEY (upper name) -> item record, weapons only."""
    if not ITEMS_PATH.exists():
        sys.exit("data/items.json missing - start the website (./run.sh) and click Refresh data first")
    return {i["key"]: i for i in json.loads(ITEMS_PATH.read_text())
            if i.get("category") in WEAPON_CATEGORIES and i.get("type") not in SKIP_TYPES and i["key"] not in NOT_IN_INVENTORY}


@dataclass
class Found:
    name: str
    rank: int | None
    raw: str
    score: float
    box: tuple[int, int, int, int]


def parse_page(img: Image.Image, names: scanner.Names,
               debug: Path | None = None, tag: str = "") -> tuple[list[Found], list[str]]:
    lines, mask = ps.find_lines(ps.text_mask(img))
    H = mask.shape[0]
    text = []
    for ln in lines:
        ln.text = ps.ocr_line(img, mask, ln)
        # names (3+ letters) or a wrapped rank line "[30]"; drops icons and the "✓ 2" slot badge
        if re.search(r"[A-Za-z]{3,}", ln.text) or re.fullmatch(r"[\[(]\s*[0-9Il|]{1,3}\s*[\])]?", ln.text):
            text.append(ln)

    found, unmatched = [], []
    for g in ps.group_labels(text):
        raw = " ".join(l.text for l in g if l.text)
        box = (min(l.x0 for l in g), g[0].y0, max(l.x1 for l in g), g[-1].y1)
        lh = g[0].y1 - g[0].y0
        if box[1] <= lh * 0.6 or box[3] >= H - lh * 0.8:   # cut by the top/bottom edge
            continue
        m = re.search(r"\[\s*(\d{1,2})", raw)
        rank = int(m.group(1)) if m else None
        label = RANK_RE.sub("", raw).strip()
        name, score = names.match(label)
        if score < MATCH_MIN:
            alt = RANK_RE.sub("", " ".join(t for t in (ps.ocr_line_gray(img, ln) for ln in g) if t)).strip()
            name2, score2 = names.match(alt)
            if score2 > score:
                label, name, score = alt, name2, score2
        if score >= MATCH_MIN and name in IGNORE:
            continue
        if score >= MATCH_MIN:
            found.append(Found(name, rank, raw, score, box))
        elif len(re.sub(r"[^A-Za-z]", "", label)) >= 4:
            unmatched.append(label)

    if debug:
        debug.mkdir(parents=True, exist_ok=True)
        img.save(debug / f"weapons_{tag}_raw.png")   # re-test with --from-images debug/weapons_*_raw.png
        im = img.convert("RGB").copy()
        d = ImageDraw.Draw(im)
        for f in found:
            d.rectangle(f.box, outline=(0, 255, 120), width=2)
            d.text((f.box[0], f.box[1] - 12), f"{f.name} [{f.rank}]", fill=(0, 255, 120))
        im.save(debug / f"weapons_{tag}.png")
    return found, unmatched


def compare(owned: dict[str, int | None], db: dict[str, dict]) -> dict[str, list[str]]:
    """Weapons marked done on the website but not found in the scan, per category."""
    inv = json.loads(INV_PATH.read_text()) if INV_PATH.exists() else {}
    missing: dict[str, list[str]] = {}
    for key, e in sorted(inv.items()):
        if key in db and e.get("status") == "done" and key not in owned:
            missing.setdefault(db[key]["category"], []).append(db[key]["name"])
    not_done = sorted(db[k]["name"] for k in owned if k in db and (inv.get(k) or {}).get("status") != "done")

    total = sum(len(v) for v in missing.values())
    print(f"\n{len(owned)} weapons in your inventory.")
    print(f"{total} weapons are marked done on the website but were NOT found (sold / used up?):")
    for cat in WEAPON_CATEGORIES:
        if cat in missing:
            print(f"\n  {cat} ({len(missing[cat])})")
            for n in missing[cat]:
                print(f"    - {n}")
    if not_done:
        print(f"\nIn your inventory but not marked done on the website ({len(not_done)}):")
        for n in not_done:
            print(f"    - {n}")
    return {"missing": missing, "owned_not_done": not_done}


def write_output(results: dict[str, Found], unmatched: set[str], out: Path, db: dict[str, dict]) -> None:
    owned = {k: results[k].rank for k in sorted(results)}
    cmp = compare(owned, db)
    data = {"scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "weapons": owned,
            "unmatched": sorted(unmatched), **cmp}
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n")
    tmp.replace(out)
    print(f"\nWrote {out}" + (f" ({len(unmatched)} unreadable labels, see 'unmatched')" if unmatched else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description="Warframe owned-weapons scanner")
    ap.add_argument("--select", action="store_true", help="(re)select the capture region")
    ap.add_argument("--compare", action="store_true", help="only re-run the comparison on the last scan")
    ap.add_argument("--scrolls", type=int, default=3, help="scroll ticks between screenshots")
    ap.add_argument("--scroll-delay", type=float, default=0.15)
    ap.add_argument("--settle", type=float, default=0.6, help="seconds to wait after scrolling")
    ap.add_argument("--scroll-backend", choices=["xdotool", "ydotool"], default="xdotool")
    ap.add_argument("--countdown", type=int, default=5)
    ap.add_argument("--max-pages", type=int, default=300)
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    ap.add_argument("--debug", action="store_true", help="save annotated pages to debug/")
    ap.add_argument("-v", "--verbose", action="store_true", help="print every tile")
    ap.add_argument("--from-images", nargs="+", type=Path, help="parse saved images only (no capture)")
    args = ap.parse_args()

    db = weapons()
    if args.compare:
        if not args.out.exists():
            sys.exit(f"{args.out} missing - scan first")
        data = json.loads(args.out.read_text())
        data.update(compare(data["weapons"], db))
        args.out.write_text(json.dumps(data, indent=1) + "\n")
        return

    if not shutil.which("tesseract"):
        sys.exit("tesseract binary not found")
    names = scanner.Names([i["name"] for i in db.values()] + ["Weapon Slots"])
    debug_dir = ROOT / "debug" if args.debug else None
    results: dict[str, Found] = {}
    unmatched: set[str] = set()

    def page(img: Image.Image, i: int) -> tuple[set[str], int]:
        found, bad = parse_page(img, names, debug_dir, f"{i:03d}")
        unmatched.update(bad)
        new = 0
        for f in found:
            if f.name not in results:
                results[f.name] = f
                new += 1
            elif f.rank is not None and (results[f.name].rank or -1) < f.rank:
                results[f.name].rank = f.rank
        print(f"page {i:3d}: {len(found):2d} weapons, {new:2d} new, total {len(results)}")
        if args.verbose:
            for f in found:
                print(f"   [{f.rank}] {f.name}   <- {f.raw!r} ({f.score:.2f})")
            for b in bad:
                print(f"   ??? {b!r}")
        return {f.name for f in found}, new

    if args.from_images:
        for i, p in enumerate(args.from_images):
            page(Image.open(p), i)
        write_output(results, unmatched, args.out, db)
        return

    cfg = scanner.load_config() or {}
    if args.select or "weapon_region" not in cfg:
        print("Select the weapons grid...")
        cfg["weapon_region"] = scanner.select_region()
        scanner.CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n")
    region = cfg["weapon_region"]
    print(f"Region: {region}")

    for s in range(args.countdown, 0, -1):
        print(f"Starting in {s}... (switch to Warframe)", end="\r", flush=True)
        time.sleep(1)
    print()

    prev: set[str] | None = None
    stale = 0
    try:
        for i in range(args.max_pages):
            seen, new = page(scanner.grab_region(region), i)
            stale = stale + 1 if new == 0 else 0
            if prev is not None and (seen == prev or stale >= 2):
                print("List stopped moving - done.")
                break
            prev = seen
            scanner.scroll(region, args.scrolls, args.scroll_backend, args.scroll_delay)
            time.sleep(args.settle)
    except KeyboardInterrupt:
        print("\nInterrupted - saving what was collected.")
    write_output(results, unmatched, args.out, db)


if __name__ == "__main__":
    main()
