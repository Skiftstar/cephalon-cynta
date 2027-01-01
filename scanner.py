#!/usr/bin/env python3
"""Warframe inventory scanner.

Screenshots a region of the screen, scrolls the equipment grid, repeats until
the list stops moving, OCRs every tile and writes done / unfinished / not_owned
JSON files. The statuses are also saved to the website's data/inventory.json.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytesseract
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
LOCAL_TESSDATA = ROOT / "tessdata"
INVENTORY_PATH = ROOT / "data" / "inventory.json"
NAMES_PATH = ROOT / "item_names.json"
NAMES_URL = "https://api.warframestat.us/items/?only=name,masterable&language=en"
MATCH_MIN = 0.8     # min similarity to snap OCR text to a known item name

BRIGHT = 200        # grey level counted as "white label background"
ROW_GAP = 25        # px; text lines break the white runs, bridge gaps up to this
MIN_LABEL_ROWS = 4  # white rows needed to accept a label
OWNED_FRAC = 0.5    # bright-pixel fraction of a label cell => owned (white label)

RANK_RE = re.compile(r"\b(MAX\s*RANK|RANK\s*\d+|UNRANKED)\b", re.I)


# --------------------------------------------------------------------------- #
# Capture / input
# --------------------------------------------------------------------------- #
def grab_fullscreen() -> Image.Image:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "shot.png"
        subprocess.run(
            ["spectacle", "-b", "-n", "-f", "-o", str(out)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(50):  # spectacle may return before the file is flushed
            if out.exists() and out.stat().st_size > 0:
                break
            time.sleep(0.1)
        img = Image.open(out)
        img.load()
        return img.convert("RGB")


def grab_region(region: dict) -> Image.Image:
    x, y, w, h = region["x"], region["y"], region["w"], region["h"]
    return grab_fullscreen().crop((x, y, x + w, y + h))


def scroll(region: dict, ticks: int, backend: str, delay: float) -> None:
    cx = region["x"] + region["w"] // 2
    cy = region["y"] + region["h"] // 2
    if backend == "xdotool":
        subprocess.run(["xdotool", "mousemove", str(cx), str(cy)], check=True)
        for _ in range(ticks):
            subprocess.run(["xdotool", "click", "5"], check=True)
            time.sleep(delay)
    elif backend == "ydotool":
        # ydotool needs ydotoold running; move pointer is absolute
        subprocess.run(["ydotool", "mousemove", "-a", "-x", str(cx), "-y", str(cy)], check=True)
        for _ in range(ticks):
            subprocess.run(["ydotool", "mousemove", "-w", "-x", "0", "-y", "-1"], check=True)
            time.sleep(delay)
    else:
        raise ValueError(backend)


# --------------------------------------------------------------------------- #
# Region selection (PyQt6 overlay over a frozen screenshot)
# --------------------------------------------------------------------------- #
def select_region() -> dict:
    from PyQt6.QtCore import QPoint, QRect, Qt
    from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
    from PyQt6.QtWidgets import QApplication, QWidget

    shot = grab_fullscreen()
    app = QApplication.instance() or QApplication(sys.argv)
    data = shot.tobytes("raw", "RGB")
    qimg = QImage(data, shot.width, shot.height, shot.width * 3, QImage.Format.Format_RGB888)
    pix = QPixmap.fromImage(qimg)

    class Selector(QWidget):
        """Shows the whole desktop screenshot letterboxed; drag maps back to real pixels."""

        def __init__(self):
            super().__init__()
            self.setWindowTitle("Drag over the item grid - Enter to confirm, Esc to cancel")
            self.start = self.end = None
            self.result = None
            self.setCursor(Qt.CursorShape.CrossCursor)

        def target(self) -> QRect:
            s = min(self.width() / shot.width, (self.height() - 40) / shot.height)
            tw, th = int(shot.width * s), int(shot.height * s)
            return QRect((self.width() - tw) // 2, 40 + (self.height() - 40 - th) // 2, tw, th)

        def to_image(self, pt: QPoint) -> tuple[int, int]:
            t = self.target()
            x = (pt.x() - t.x()) * shot.width / t.width()
            y = (pt.y() - t.y()) * shot.height / t.height()
            return (int(min(max(x, 0), shot.width)), int(min(max(y, 0), shot.height)))

        def paintEvent(self, _):
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(20, 20, 20))
            p.drawPixmap(self.target(), pix)
            if self.start and self.end:
                p.setPen(QPen(QColor(0, 200, 255), 2))
                p.drawRect(QRect(self.start, self.end).normalized())
                (x0, y0), (x1, y1) = self.to_image(self.start), self.to_image(self.end)
                info = f"  [{min(x0,x1)},{min(y0,y1)} {abs(x1-x0)}x{abs(y1-y0)}]"
            else:
                info = ""
            p.setPen(QColor(255, 255, 255))
            p.drawText(12, 26, "Drag a box around the equipment grid (all 8 columns). "
                               "Enter = confirm, Esc = cancel" + info)

        def mousePressEvent(self, e):
            self.start = self.end = e.position().toPoint()
            self.update()

        def mouseMoveEvent(self, e):
            self.end = e.position().toPoint()
            self.update()

        def mouseReleaseEvent(self, e):
            self.end = e.position().toPoint()
            self.update()

        def keyPressEvent(self, e):
            if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.start and self.end:
                (x0, y0), (x1, y1) = self.to_image(self.start), self.to_image(self.end)
                self.result = {"x": min(x0, x1), "y": min(y0, y1),
                               "w": abs(x1 - x0), "h": abs(y1 - y0)}
                self.close()
            elif e.key() == Qt.Key.Key_Escape:
                self.close()

    w = Selector()
    w.showMaximized()
    app.exec()
    if not w.result or w.result["w"] < 50 or w.result["h"] < 50:
        sys.exit("No region selected.")
    return w.result


# --------------------------------------------------------------------------- #
# Known item names (for OCR correction)
# --------------------------------------------------------------------------- #
class Names:
    def __init__(self, names: list[str]):
        self.by_key = {self.key(n): n.upper() for n in names}
        self.keys = list(self.by_key)

    @staticmethod
    def key(text: str) -> str:
        return re.sub(r"[^A-Z0-9&]", "", text.upper())

    def match(self, text: str) -> tuple[str, float]:
        k = self.key(text)
        if not k or not self.keys:
            return text, 0.0
        if k in self.by_key:
            return self.by_key[k], 1.0
        best = difflib.get_close_matches(k, self.keys, n=1, cutoff=0.0)
        if not best:
            return text, 0.0
        return self.by_key[best[0]], difflib.SequenceMatcher(None, k, best[0]).ratio()


def load_names(update: bool = False) -> Names:
    if update or not NAMES_PATH.exists():
        print("Downloading item name list from api.warframestat.us ...")
        try:
            req = urllib.request.Request(NAMES_URL, headers={"User-Agent": "warframe-inventory-scanner"})
            with urllib.request.urlopen(req, timeout=60) as r:
                items = json.load(r)
            names = sorted({i["name"] for i in items if i.get("masterable") and isinstance(i.get("name"), str)})
            NAMES_PATH.write_text(json.dumps(names, indent=1) + "\n")
        except Exception as e:  # noqa: BLE001
            print(f"  could not download names ({e}); OCR text will be used as-is")
            return Names([])
    return Names(json.loads(NAMES_PATH.read_text()))


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #
@dataclass
class Tile:
    name: str
    status: str  # done | unfinished | not_owned
    rank: str
    box: tuple[int, int, int, int]


@dataclass
class Grid:
    """Tile geometry. Persisted across pages because the grid only scrolls in whole rows."""
    col_x: list[int]
    width: int
    pitch: float
    rows: list[int]        # label bottom y per visible row
    label_h: int           # standard (2-line) label height
    row_pitch: int | None


def white_runs(gray: np.ndarray, lo: int, hi: int) -> list[tuple[int, int, int]]:
    """Horizontal runs of bright pixels with length in [lo, hi] -> (y, x0, x1)."""
    b = gray > BRIGHT
    pad = np.zeros((b.shape[0], 1), bool)
    d = np.diff(np.hstack([pad, b, pad]).astype(np.int8), axis=1)
    out = []
    for y in range(b.shape[0]):
        starts, ends = np.flatnonzero(d[y] == 1), np.flatnonzero(d[y] == -1)
        out += [(y, a, z) for a, z in zip(starts, ends) if lo <= z - a <= hi]
    return out


def cluster(values: list[int], tol: int) -> list[tuple[float, int]]:
    """Group sorted ints within tol -> (mean, count)."""
    groups: list[list[int]] = []
    for v in sorted(values):
        if groups and v - groups[-1][-1] <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [(float(np.mean(g)), len(g)) for g in groups]


def fit_grid(gray: np.ndarray, columns: int, prev: Grid | None) -> tuple[Grid | None, list]:
    """Fit the tile grid from the white label bars of owned tiles.

    Owned labels are white bars of identical width at x0 + k*pitch; a couple of them anywhere
    on the page are enough to place all columns. Returns (grid, aligned runs).
    """
    h, w = gray.shape
    approx = w / columns
    runs = white_runs(gray, int(0.5 * approx), int(0.98 * approx))

    # --- columns
    width = prev.width if prev else None
    if runs:
        lens = np.bincount([z - a for _, a, z in runs])
        if lens.max() >= 10:
            width = int(lens.argmax())
    if width is None:
        return prev, []
    runs = [r for r in runs if abs(r[2] - r[1] - width) <= 2]
    starts = [c for c, n in cluster([a for _, a, _ in runs], 2) if n >= 8]

    if len(starts) >= 2:
        c0 = starts[0]
        cand = [(c - c0) / round((c - c0) / approx) for c in starts[1:] if round((c - c0) / approx) > 0]
        pitch = float(np.median(cand)) if cand else approx
        x0 = float(np.median([c - round((c - c0) / pitch) * pitch for c in starts]))
        x0 -= np.floor((x0 + 3) / pitch) * pitch
        col_x = [round(x0 + k * pitch) for k in range(columns + 1)]
        col_x = [x for x in col_x if x >= -3 and x + width <= w + 3][:columns]
    elif prev:
        col_x, pitch = prev.col_x, prev.pitch
    else:
        return None, []

    # --- rows: runs aligned with a column, grouped vertically; label bottom is shared per row
    aligned = [r for r in runs if min(abs(r[1] - x) for x in col_x) <= 3]
    groups: list[list[int]] = []
    for y in sorted({y for y, _, _ in aligned}):
        if groups and y - groups[-1][-1] <= ROW_GAP:
            groups[-1].append(y)
        else:
            groups.append([y])
    groups = [g for g in groups if len(g) >= MIN_LABEL_ROWS and g[0] > 0 and g[-1] < h - 1]
    rows = [g[-1] + 1 for g in groups]
    heights = [g[-1] + 1 - g[0] for g in groups]

    label_h = prev.label_h if prev else None
    if heights:
        # most common height = 2-line label; 3-line labels are taller
        label_h = min(heights) if label_h is None else min(label_h, min(heights))
    row_pitch = prev.row_pitch if prev else None
    if len(rows) >= 2:
        row_pitch = int(np.median(np.diff(rows)))

    if not rows and prev:
        rows = prev.rows
    elif row_pitch and label_h:
        # add rows that only contain unowned tiles
        extra = []
        for r in rows:
            for k in range(-4, 5):
                y = r + k * row_pitch
                if y - label_h >= 0 and y <= h and all(abs(y - q) > row_pitch // 2 for q in rows + extra):
                    extra.append(y)
        rows = sorted(rows + extra)
    if label_h is None:
        return None, []
    return Grid(col_x, width, pitch, rows, label_h, row_pitch), aligned


def _tess_cfg() -> str:
    cfg = "--psm 6"
    if (LOCAL_TESSDATA / "eng.traineddata").exists():
        cfg += f' --tessdata-dir "{LOCAL_TESSDATA}"'
    return cfg


def _ocr_words(img: Image.Image) -> list[list[tuple[str, float]]]:
    """OCR -> lines of (word, confidence), with non-word junk removed."""
    d = pytesseract.image_to_data(img, lang="eng", config=_tess_cfg(), output_type=pytesseract.Output.DICT)
    lines: dict[tuple, list[tuple[str, float]]] = {}
    for i, word in enumerate(d["text"]):
        word = re.sub(r"[^A-Za-z0-9&'\-]", "", word)
        if not word:
            continue
        if word != "&" and len(re.sub(r"[^A-Za-z]", "", word)) < 2 and not re.fullmatch(r"\d+", word):
            continue
        key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        lines.setdefault(key, []).append((word, float(d["conf"][i])))
    return [ws for _, ws in sorted(lines.items())]


def _keep(words: list[list[tuple[str, float]]], min_conf: float) -> tuple[list[str], float]:
    """Drop words under min_conf -> (lines, mean confidence)."""
    kept = [[(w, c) for w, c in ln if c >= min_conf] for ln in words]
    confs = [c for ln in kept for _, c in ln]
    lines = [" ".join(w for w, _ in ln) for ln in kept if ln]
    return lines, (float(np.mean(confs)) if confs else 0.0)


def _ocr_lines(img: Image.Image, min_conf: int) -> tuple[list[str], float]:
    return _keep(_ocr_words(img), min_conf)


def split_rank(lines: list[str]) -> tuple[str, str]:
    """-> (name, rank text) where the rank is on the last line that mentions it."""
    for i in range(len(lines) - 1, -1, -1):
        m = RANK_RE.search(lines[i])
        if m:
            return " ".join(lines[:i]), re.sub(r"\s+", " ", m.group(1).upper())
    return " ".join(lines), ""


DARK_VARIANTS = [(30, 14), (30, 11), (20, 8), (20, 11), (12, 8), (20, 14), (30, 8), (12, 11)]


def read_cell(cell: Image.Image, dark: bool, names: Names) -> tuple[str, str]:
    """OCR a label cell -> (name, rank). Name is snapped to a known item when close enough."""
    g = ImageOps.grayscale(cell)
    if not dark:
        best = ("", "", -1.0)
        for thr in (140, 170, 110):
            big = g.resize((g.width * 3, g.height * 3), Image.Resampling.LANCZOS)
            name, rank = split_rank(_ocr_lines(big.point(lambda v, t=thr: 255 if v > t else 0), 30)[0])
            matched, ratio = names.match(name)
            if ratio > best[2]:
                best = (matched if ratio >= MATCH_MIN else name, rank, ratio)
            if ratio == 1.0:
                break
        return normalize(best[0]), best[1]

    # Unowned tiles: dark-grey text on a translucent grey bar, with tile art bleeding through.
    # Text = pixels clearly darker than their neighbourhood. Several blur/contrast settings are
    # tried; the one whose text best matches a known item name wins.
    g = g.crop((1, 0, g.width - 1, g.height - 4))
    g = g.resize((g.width * 3, g.height * 3), Image.Resampling.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    blurs: dict[int, np.ndarray] = {}
    best = ("", "", -1.0, 0.0)  # name, rank, ratio, conf
    for radius, delta in DARK_VARIANTS:
        if radius not in blurs:
            blurs[radius] = np.asarray(g.filter(ImageFilter.BoxBlur(radius)), dtype=np.int16)
        m = Image.fromarray(np.where(a - blurs[radius] < -delta, 0, 255).astype(np.uint8))
        words = [[(w, c) for w, c in ln if not w.isdigit()] for ln in _ocr_words(m)]
        # confident words only; low-confidence text is accepted only on an exact name match
        for min_conf in (50, 0):
            lines, conf = _keep(words, min_conf)
            name, rank = split_rank(lines)
            if not name:
                continue
            matched, ratio = names.match(name)
            if min_conf == 0 and ratio < 1.0:
                continue
            if (ratio, conf) > (best[2], best[3]):
                best = (matched if ratio >= MATCH_MIN else name, rank, ratio, conf)
        if best[2] == 1.0:
            break
    return normalize(best[0]), best[1]


def parse_page(img: Image.Image, columns: int, names: Names, grid: Grid | None = None,
               debug_dir: Path | None = None, tag: str = "") -> tuple[list[Tile], Grid | None]:
    rgb = img.convert("RGB")
    gray = np.asarray(rgb.convert("L"))
    grid, aligned = fit_grid(gray, columns, grid)
    tiles: list[Tile] = []
    if grid is None:
        return tiles, grid

    for bottom in grid.rows:
        for cx in grid.col_x:
            x0, x1 = max(cx + 4, 0), cx + grid.width - 4
            std_top = max(bottom - grid.label_h, 0)
            owned = (gray[std_top:bottom - 6, x0:x1] > BRIGHT).mean() > OWNED_FRAC
            top = std_top
            if owned:  # 3+ line names make the white label taller: grow upward across text rows
                y, limit = std_top - 1, max(bottom - 2 * grid.label_h, 0)
                while y >= limit and top - y <= ROW_GAP:
                    if (gray[y, x0:x1] > BRIGHT).mean() > 0.6:
                        top = y
                    y -= 1
            box = (max(cx, 0), max(top, 0), cx + grid.width, bottom)
            name, rank = read_cell(rgb.crop(box), not owned, names)
            if not name:
                continue
            if not owned and not rank:
                status = "not_owned"
            elif rank == "MAX RANK":
                status = "done"
            else:
                status = "unfinished"
            tiles.append(Tile(name, status, rank, box))

    if debug_dir:
        debug_dir.mkdir(parents=True, exist_ok=True)
        ann = rgb.copy()
        d = ImageDraw.Draw(ann)
        color = {"done": (0, 220, 0), "unfinished": (255, 160, 0), "not_owned": (255, 0, 0)}
        for t in tiles:
            d.rectangle(t.box, outline=color[t.status], width=2)
            d.text((t.box[0] + 2, t.box[1] - 12), f"{t.name} [{t.status}]", fill=color[t.status])
        rgb.save(debug_dir / f"{tag}_raw.png")
        ann.save(debug_dir / f"{tag}_annotated.png")
    return tiles, grid


def normalize(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip().upper()


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def merge(results: dict[str, Tile], tiles: list[Tile]) -> int:
    new = 0
    for t in tiles:
        if t.name not in results:
            new += 1
            results[t.name] = t
    return new


def write_output(results: dict[str, Tile], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    buckets: dict[str, list[str]] = {"done": [], "unfinished": [], "not_owned": []}
    for t in results.values():
        buckets[t.status].append(t.name)
    for key, names in buckets.items():
        (out / f"{key}.json").write_text(json.dumps(sorted(names), indent=2) + "\n")
    print(f"\nWrote {out}/: done={len(buckets['done'])} "
          f"unfinished={len(buckets['unfinished'])} not_owned={len(buckets['not_owned'])}")


def update_inventory(results: dict[str, Tile]) -> None:
    """Save the scanned statuses for the website, everything else in the inventory is kept."""
    if not results:
        return
    try:
        inv = json.loads(INVENTORY_PATH.read_text())
    except FileNotFoundError:
        inv = {}
    except ValueError as e:  # never overwrite an inventory we can't read
        sys.exit(f"{INVENTORY_PATH} is not valid JSON, statuses were not saved: {e}")

    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    new = changed = 0
    for t in results.values():
        entry = inv.get(t.name)
        if entry is None:
            inv[t.name] = {"status": t.status, "notes": "", "wishlist": False, "priority": 0,
                           "planned": False, "parts": {}, "builds": [], "updated": now}
            new += 1
        elif entry.get("status") != t.status:
            print(f"  {t.name}: {entry.get('status')} -> {t.status}")
            entry.update(status=t.status, updated=now)
            changed += 1

    INVENTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = INVENTORY_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(inv, indent="\t", sort_keys=True, ensure_ascii=False))
    os.replace(tmp, INVENTORY_PATH)
    print(f"Updated {INVENTORY_PATH}: {new} new items, {changed} changed statuses")


def load_config() -> dict | None:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text())
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Warframe equipment inventory scanner")
    ap.add_argument("--select", action="store_true", help="(re)select the capture region")
    ap.add_argument("--columns", type=int, help="tiles per row (default 8, saved in config)")
    ap.add_argument("--scrolls", type=int, default=2, help="scroll ticks between screenshots")
    ap.add_argument("--scroll-delay", type=float, default=0.15, help="seconds between scroll ticks")
    ap.add_argument("--settle", type=float, default=0.6, help="seconds to wait after scrolling")
    ap.add_argument("--scroll-backend", choices=["xdotool", "ydotool"], default="xdotool")
    ap.add_argument("--countdown", type=int, default=5, help="seconds before starting (focus Warframe!)")
    ap.add_argument("--max-pages", type=int, default=500)
    ap.add_argument("--out", type=Path, default=ROOT / "output")
    ap.add_argument("--debug", action="store_true", help="save screenshots + annotations to debug/")
    ap.add_argument("--update-names", action="store_true", help="re-download the item name list")
    ap.add_argument("-v", "--verbose", action="store_true", help="print every tile")
    ap.add_argument("--from-images", nargs="+", type=Path, help="parse saved images only (no capture)")
    args = ap.parse_args()

    if not shutil.which("tesseract"):
        sys.exit("tesseract binary not found")

    cfg = load_config() or {}
    columns = args.columns or cfg.get("columns", 8)
    debug_dir = ROOT / "debug" if args.debug else None
    if debug_dir and debug_dir.exists():
        shutil.rmtree(debug_dir)

    names = load_names(args.update_names)
    results: dict[str, Tile] = {}

    if args.from_images:
        grid = None
        for i, p in enumerate(args.from_images):
            tiles, grid = parse_page(Image.open(p), columns, names, grid, debug_dir, f"{i:03d}")
            new = merge(results, tiles)
            print(f"{p.name}: {len(tiles)} tiles, {new} new")
            if args.verbose:
                for t in tiles:
                    print(f"  {t.status:10} {t.name}  ({t.rank or '-'})")
        write_output(results, args.out)
        return

    if args.select or "region" not in cfg:
        print("Select the grid region...")
        cfg["region"] = select_region()
    cfg["columns"] = columns
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n")
    region = cfg["region"]
    print(f"Region: {region}, columns={columns}")

    for s in range(args.countdown, 0, -1):
        print(f"Starting in {s}... (switch to Warframe)", end="\r", flush=True)
        time.sleep(1)
    print()

    prev: set[str] | None = None
    grid: Grid | None = None
    stale = 0
    try:
        for page in range(args.max_pages):
            img = grab_region(region)
            tiles, grid = parse_page(img, columns, names, grid, debug_dir, f"{page:03d}")
            page_names = {t.name for t in tiles}
            new = merge(results, tiles)
            print(f"page {page:3d}: {len(tiles):2d} tiles, {new:2d} new, total {len(results)}")
            stale = stale + 1 if new == 0 else 0
            if prev is not None and (page_names == prev or stale >= 2):
                print("List stopped moving - done.")
                break
            prev = page_names
            scroll(region, args.scrolls, args.scroll_backend, args.scroll_delay)
            time.sleep(args.settle)
    except KeyboardInterrupt:
        print("\nInterrupted - saving what was collected.")
    write_output(results, args.out)
    update_inventory(results)


if __name__ == "__main__":
    main()
