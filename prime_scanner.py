#!/usr/bin/env python3
"""Warframe prime-parts scanner.

Screenshots a region of the Inventory > Prime Parts grid, reads every tile's
name (light-blue label) and count badge (the "✓ 3" in the top-left corner;
no badge = 1), scrolls, and repeats until the list stops moving.

Writes output/prime_parts.json: {"scanned_at", "parts": {NAME: count}, "unmatched": [...]}.
The website (./run.sh) reads that file and shows which prime sets you can build.

Reuses capture / region selection / scrolling from scanner.py.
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

import numpy as np
import pytesseract
from PIL import Image, ImageDraw

import scanner

ROOT = Path(__file__).resolve().parent
ITEMS_PATH = ROOT / "data" / "items.json"
OUT_PATH = ROOT / "output" / "prime_parts.json"
MATCH_MIN = 0.86      # min similarity to accept an OCR'd label as a known part
UPSCALE = 3


# --------------------------------------------------------------------------- #
# Known part names
# --------------------------------------------------------------------------- #
def part_names() -> dict[str, str]:
    """display name variant -> canonical part name ("ACCELTRA PRIME BARREL").

    Non-blueprint parts are also accepted with a trailing " Blueprint"
    (warframe / archwing / sentinel parts show as e.g. "Ash Prime Neuroptics Blueprint").
    """
    if not ITEMS_PATH.exists():
        sys.exit("data/items.json missing - start the website (./run.sh) and click Refresh data first")
    out: dict[str, str] = {}
    for it in json.loads(ITEMS_PATH.read_text()):
        if not it.get("prime"):
            continue
        for c in it.get("components") or []:
            if c.get("kind") != "part":
                continue
            canon = f"{it['name']} {c['name']}".upper()
            out[canon] = canon
            if c["name"] != "Blueprint":
                out[f"{canon} BLUEPRINT"] = canon
    return out


# --------------------------------------------------------------------------- #
# Page parsing
# --------------------------------------------------------------------------- #
@dataclass
class Label:
    x0: int
    y0: int
    x1: int
    y1: int
    text: str = ""
    glyphs: int = 0   # separate ink blobs left to right

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2


def text_mask(img: Image.Image) -> np.ndarray:
    """Light-blue UI text (~#66b0ff), incl. anti-aliased edges; item art (gold/grey) is excluded."""
    a = np.asarray(img.convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b > 140) & (b - r > 70) & (g > r + 30) & (g < b)


def runs(profile: np.ndarray, gap: int) -> list[tuple[int, int]]:
    """Index ranges where profile > 0, bridging holes up to `gap`."""
    idx = np.flatnonzero(profile)
    if not len(idx):
        return []
    out, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > gap + 1:
            out.append((start, prev + 1))
            start = i
        prev = i
    out.append((start, prev + 1))
    return out


def drop_long_runs(mask: np.ndarray, max_len: int, axis: int) -> np.ndarray:
    """Remove straight runs longer than max_len (blueprint grid lines, tile borders)."""
    m = mask if axis == 0 else mask.T
    out = m.copy()
    for c in np.flatnonzero(m.sum(0) > max_len):
        for a, b in runs(m[:, c], gap=0):
            if b - a > max_len:
                out[a:b, c] = False
    return out if axis == 0 else out.T


def text_rows(block: np.ndarray) -> list[tuple[int, int]]:
    """Row runs with real ink in a crop: one per text line (specks above/below are too short and dropped)."""
    prof = block.sum(1)
    if not prof.any():
        return []
    return [r for r in runs(prof >= max(2, prof.max() * 0.12), gap=1) if r[1] - r[0] >= 8]


def _lines(mask: np.ndarray, h_est: int) -> list[Label]:
    """Bands of inked rows -> per-tile segments (split at gaps wider than a word space) ->
    text rows inside each segment (judged locally, so a lone first line isn't drowned out
    by a busier row elsewhere) -> lines, split again at gaps relative to that line's height."""
    lines = []
    for y0, y1 in runs(mask.sum(1) >= 2, gap=1):
        if y1 - y0 < 8:
            continue
        band = mask[y0:y1]
        for sx0, sx1 in runs(band.any(0), gap=max(5, int(h_est * 0.6))):
            seg = band[:, sx0:sx1]
            for a, b in text_rows(seg):
                sub = seg[a:b]
                for x0, x1 in runs(sub.any(0), gap=max(5, int(max(b - a, h_est) * 0.6))):
                    if x1 - x0 < 6:
                        continue
                    piece = sub[:, x0:x1]
                    ys = np.flatnonzero(piece.any(1))
                    ln = Label(sx0 + x0, y0 + a + ys[0], sx0 + x1, y0 + a + ys[-1] + 1)
                    ln.glyphs = len(runs(piece.any(0), gap=1))
                    lines.append(ln)
    return lines


def find_lines(mask: np.ndarray) -> tuple[list[Label], np.ndarray]:
    """A first pass estimates the text height; then long straight lines (blueprint grid,
    tile borders) are removed and it runs again with that height."""
    h = 16
    for _ in range(2):
        first = _lines(mask, h)
        if not first:
            return [], mask
        h = int(np.median([l.y1 - l.y0 for l in first]))
    mask = drop_long_runs(drop_long_runs(mask, int(h * 2.2), 0), int(h * 3.5), 1)
    return _lines(mask, h), mask


def ocr_line(img: Image.Image, mask: np.ndarray, ln: Label, psm: int = 7) -> str:
    pad = 6  # white margin around the cropped ink helps tesseract
    ink = np.where(mask[ln.y0:ln.y1, ln.x0:ln.x1], 0, 255).astype(np.uint8)
    crop = Image.fromarray(np.pad(ink, pad, constant_values=255))
    crop = crop.resize((crop.width * UPSCALE, crop.height * UPSCALE), Image.LANCZOS)
    cfg = scanner._tess_cfg().replace("--psm 6", f"--psm {psm}")
    txt = pytesseract.image_to_string(crop, lang="eng", config=cfg)
    return re.sub(r"\s+", " ", txt).strip()


def ocr_line_gray(img: Image.Image, ln: Label) -> str:
    """Fallback: anti-aliased grayscale crop (text color -> dark on light), which tesseract sometimes reads better."""
    pad = 4
    box = (max(0, ln.x0 - pad), max(0, ln.y0 - pad), min(img.width, ln.x1 + pad), min(img.height, ln.y1 + pad))
    a = np.asarray(img.convert("RGB").crop(box)).astype(int)
    # closeness to the label blue: high G and B, low R
    v = np.clip((a[..., 1] + a[..., 2]) / 2 - a[..., 0] * 0.5, 0, 255)
    v = 255 - (v - v.min()) / max(1, np.ptp(v)) * 255
    crop = Image.fromarray(v.astype(np.uint8))
    crop = crop.resize((crop.width * UPSCALE, crop.height * UPSCALE), Image.LANCZOS)
    cfg = scanner._tess_cfg().replace("--psm 6", "--psm 7")
    return re.sub(r"\s+", " ", pytesseract.image_to_string(crop, lang="eng", config=cfg)).strip()


def group_labels(lines: list[Label]) -> list[list[Label]]:
    """Stack lines that belong to one tile label (next line directly below, centered alike)."""
    lines = sorted(lines, key=lambda l: (l.y0, l.x0))
    groups: list[list[Label]] = []
    for ln in lines:
        h = ln.y1 - ln.y0
        for g in groups:
            last = g[-1]
            if 0 <= ln.y0 - last.y1 <= max(10, h * 0.8) and abs(ln.cx - last.cx) < max(last.x1 - last.x0, ln.x1 - ln.x0) * 0.6:
                g.append(ln)
                break
        else:
            groups.append([ln])
    return groups


BADGE_RE = re.compile(r"(\d{1,3})\s*$")


@dataclass
class Found:
    name: str          # canonical part name
    count: int
    tile: str          # name as shown on the tile ("... CHASSIS" and "... CHASSIS BLUEPRINT" are separate tiles)
    raw: str
    score: float
    box: tuple[int, int, int, int]


def parse_page(img: Image.Image, names: scanner.Names, canon: dict[str, str],
               debug: Path | None = None, tag: str = "") -> tuple[list[Found], list[str]]:
    lines, mask = find_lines(text_mask(img))
    H = mask.shape[0]

    # classify single lines first: count badges ("✓ 3": check icon + digits = 2+ blobs, short)
    # and icons (blueprint / category icons: short, no real word) must not join a label group
    badges, text = [], []
    for ln in lines:
        ln.text = ocr_line(img, mask, ln)
        h, w = ln.y1 - ln.y0, ln.x1 - ln.x0
        if w < h * 4:
            m = BADGE_RE.search(ln.text)
            if m and ln.glyphs >= 2 and not re.search(r"[A-Za-z]{3,}", ln.text):
                badges.append(((ln.x0, ln.y0, ln.x1, ln.y1), int(m.group(1))))
                continue
            if not re.search(r"[A-Za-z]{3,}", ln.text):
                continue
        text.append(ln)

    labels, unmatched = [], []
    for g in group_labels(text):
        raw = " ".join(l.text for l in g if l.text)
        box = (min(l.x0 for l in g), g[0].y0, max(l.x1 for l in g), g[-1].y1)
        lh = g[0].y1 - g[0].y0
        # a label cut by the top/bottom edge could match the wrong part
        # (bottom: a hidden 2nd line "Blueprint" would turn a blueprint into the crafted part)
        if box[1] <= lh * 0.6 or box[3] >= H - lh * 0.8:
            continue
        name, score = names.match(raw)
        if score < MATCH_MIN and len(g) > 1:
            alt = " ".join(t for t in (ocr_line_gray(img, ln) for ln in g) if t)
            name2, score2 = names.match(alt)
            if score2 > score:
                raw, name, score = alt, name2, score2
        if score >= MATCH_MIN and name in canon:
            labels.append(Found(canon[name], 1, name, raw, score, box))
        elif len(re.sub(r"[^A-Za-z]", "", raw)) >= 6 and re.search(r"[A-Za-z]{4,}", raw):
            unmatched.append(raw)

    # a badge sits in the top-left corner of the tile whose label is below it
    if labels:
        widths = sorted(l.box[2] - l.box[0] for l in labels)
        for (bx0, by0, bx1, by1), n in badges:
            lh = by1 - by0
            # same tile only: the label starts within ~one tile height below the badge
            cands = [l for l in labels if by1 < l.box[1] < by1 + lh * 7.5 and l.box[0] - widths[-1] < bx0 < l.box[2]
                     and bx0 < (l.box[0] + l.box[2]) / 2]
            if cands:
                tgt = min(cands, key=lambda l: (l.box[1] - by1) + abs((l.box[0] + l.box[2]) / 2 - bx1) * 0.5)
                tgt.count = max(tgt.count, n)

    if debug:
        debug.mkdir(parents=True, exist_ok=True)
        img.save(debug / f"prime_{tag}_raw.png")   # re-test with --from-images debug/prime_*_raw.png
        im = img.convert("RGB").copy()
        d = ImageDraw.Draw(im)
        for l in labels:
            d.rectangle(l.box, outline=(0, 255, 120), width=2)
            d.text((l.box[0], l.box[1] - 12), f"{l.name} x{l.count}", fill=(0, 255, 120))
        for b, n in badges:
            d.rectangle(b, outline=(255, 200, 0), width=2)
        im.save(debug / f"prime_{tag}.png")
    return labels, unmatched


def merge(results: dict[str, Found], found: list[Found]) -> int:
    """Per tile, the highest count seen wins (a badge can be cut off on one page and visible on the next)."""
    new = 0
    for f in found:
        old = results.get(f.tile)
        if old is None:
            results[f.tile] = f
            new += 1
        elif f.count > old.count:
            old.count = f.count
    return new


def write_output(results: dict[str, Found], unmatched: set[str], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    parts: dict[str, int] = {}
    for f in results.values():   # blueprint + already crafted component both count toward the set
        parts[f.name] = parts.get(f.name, 0) + f.count
    data = {
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "parts": dict(sorted(parts.items())),
        "tiles": {k: results[k].count for k in sorted(results)},
        "unmatched": sorted(unmatched),
    }
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n")
    tmp.replace(out)
    total = sum(f.count for f in results.values())
    print(f"\nWrote {out}: {len(parts)} different parts ({len(results)} tiles), {total} in total"
          + (f", {len(unmatched)} unreadable labels (see 'unmatched')" if unmatched else ""))


# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description="Warframe prime parts scanner")
    ap.add_argument("--select", action="store_true", help="(re)select the capture region")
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

    if not shutil.which("tesseract"):
        sys.exit("tesseract binary not found")
    canon = part_names()
    names = scanner.Names(list(canon))
    debug_dir = ROOT / "debug" if args.debug else None
    results: dict[str, Found] = {}
    unmatched: set[str] = set()

    def page(img: Image.Image, i: int) -> tuple[set[str], int]:
        found, bad = parse_page(img, names, canon, debug_dir, f"{i:03d}")
        unmatched.update(bad)
        new = merge(results, found)
        print(f"page {i:3d}: {len(found):2d} tiles, {new:2d} new, total {len(results)}")
        if args.verbose:
            for f in found:
                print(f"   {f.count:>3}x {f.tile}   <- {f.raw!r} ({f.score:.2f})")
            for b in bad:
                print(f"   ??? {b!r}")
        return {f.tile for f in found}, new

    if args.from_images:
        for i, p in enumerate(args.from_images):
            page(Image.open(p), i)
        write_output(results, unmatched, args.out)
        return

    cfg = scanner.load_config() or {}
    if args.select or "prime_region" not in cfg:
        print("Select the prime parts grid...")
        cfg["prime_region"] = scanner.select_region()
        scanner.CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n")
    region = cfg["prime_region"]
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
    write_output(results, unmatched, args.out)


if __name__ == "__main__":
    main()
