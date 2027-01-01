# AI Usage

> [!WARNING]
> Everything on this branch is written by Claude: the Python backend, the webpage, the Scanners and the data pull from https://github.com/wfcd/warframe-items. My own Backend and Frontend are on the `main` branch.

The scanners will probably mostly stay written by Claude, I'll clean them up a bit and that'll be it. While I hate AI Usage, I don't think I could've made the scanners properly without Claude constantly analyzing screenshots for errors and finetuning the OCR

# What is this?

This Repo gives you a few tools:

- A handful of scanners that:
  - Scan your profile for Mastered Weapons/Warframe/etc
  - Scan your Prime parts to give you a list of completed Sets
  - Scan your weapons tab in the inventory to give you a list of weapons you mastered, but are gone from your inventory now (to find items you sold at some point)
- A backend + webpage displaying the information, where you can:
  - Find information about items (droptables, etc)
  - Mark items for your priority wishlist
  - Filter based on Type, Not Mastered, etc
  - Add Builds and Notes to Items

Years ago I made something similiar as a discord bot, you can still find it in the `discord-bot` branch, but I felt like I needed something more easy to use for myself, so I made this instead.

# Rest of Readme by AI

Explanation of how to set up the scanners and the website is by Claude.

# Warframe Equipment Scanner

Scrolls through the Warframe equipment grid, OCRs every tile and writes:

- `output/done.json` – tiles showing **MAX RANK**
- `output/unfinished.json` – owned, not max rank
- `output/not_owned.json` – greyed-out tiles

## Setup (KDE Wayland)

```sh
python3 -m venv --system-site-packages .venv   # system PyQt6 is used for region selection
.venv/bin/pip install -r requirements.txt
```

Needs `spectacle`, `xdotool` and `tesseract`. For the English OCR data, install `tesseract-data-eng`
system-wide or put `eng.traineddata` into `./tessdata/`, which is used first if it exists.

On first run the list of masterable item names is downloaded from api.warframestat.us into
`item_names.json` (refresh with `--update-names`). OCR results are snapped to these names, which fixes
misreads of the faint greyed-out tiles. Names not in the list (e.g. Amps) are kept as read.

**KDE prompt:** the first time xdotool scrolls, Plasma shows _"xdotool is asking to control input
devices"_ — click **Always allow**, otherwise the first scroll is blocked and the popup covers tiles.

## Usage

1. Open the equipment screen in Warframe, scrolled to the top.
2. `.venv/bin/python scanner.py` – first run asks you to drag a box over the grid (saved to `config.json`;
   redo with `--select`). Select the full width of all 8 columns.
3. Switch to Warframe during the 5 s countdown and leave the mouse alone until it finishes. Ctrl+C stops
   early and still saves the results.

Useful flags: `--scrolls 2`, `--settle 0.6`, `--scroll-backend ydotool`, `--debug` (saves annotated
screenshots to `debug/`), `--from-images a.png b.png` (parse saved screenshots only).

After a scan, the statuses are also saved to the website's `data/inventory.json`, which is created if it doesn't
exist. Notes, parts, wishlist and builds are kept. Reload the page to see the changes. `--from-images` only writes
to `output/` and leaves the inventory alone.

The two scanners below also need `data/items.json`, which the [website](#website) downloads on its first start.

### Prime parts

1. Open **Inventory → Prime Parts** in Warframe, scrolled to the top.
2. `.venv/bin/python prime_scanner.py` – first run asks for its own region (saved as `prime_region` in
   `config.json`; redo with `--select`). Drag over the whole tile grid.
3. Switch to Warframe during the countdown. It scrolls 3 ticks per page (`--scrolls`) until the list stops moving.

Writes `output/prime_parts.json` (part name → count; tiles without a count badge count as 1). `-v` prints
every tile, `--debug` saves annotated pages, `--from-images` parses saved screenshots.

On the website, click the **Arsenal** title (top left) to switch to **Prime Sets**: complete sets, partial sets
with missing parts, spare parts and their ducat value. Reload the page after a new scan.

### Owned weapons (find sold weapons)

1. Open **Inventory → Weapons** in Warframe, scrolled to the top.
2. `.venv/bin/python weapon_scanner.py` – first run asks for its region (`weapon_region` in `config.json`;
   redo with `--select`). Scrolls like the prime scanner.
3. Prints every weapon marked **done** on the website that wasn't found in the inventory (sold / used up),
   grouped into primary / secondary / melee (companion, arch and Zaw/Kitgun weapons are ignored),
   plus weapons you own that aren't marked done yet.

Writes `output/weapons.json`. `--compare` re-runs the comparison after you changed statuses on the website.

## Website

Needs only Python 3.9+, no extra packages. One command starts the server, which also serves the page:

```sh
./run.sh               # http://127.0.0.1:8765
./run.sh --open        # same, and opens it in the browser
./run.sh --port 9000   # use another port
```

Ctrl+C stops it. The server (`server.py`) only listens on 127.0.0.1, the page itself is in `web/`.

- **Item data** from [WFCD/warframe-items](https://github.com/WFCD/warframe-items) is cached in `data/items.json`
  together with each item's own picture in `data/img/` (no component/resource images). It is downloaded
  automatically on the first start. Click **Refresh data** to update it; only missing images are fetched again.
- **Your inventory** lives in `data/inventory.json`: status, notes, owned parts checklist, wishlist/priority and
  builds. Build screenshots are stored in `data/uploads/`.
- **Scan results**: `scanner.py` updates the inventory itself, so reloading the page is enough. **Import scan**
  reads the statuses from `output/*.json` again, which overwrites statuses you changed by hand since that scan.
- Search matches item names and materials; tick **locations** to search drop sources too (e.g. `lith a11`,
  `lephantis`). Filters and sorting are kept in the URL, so a filtered view can be bookmarked. `/` focuses the
  search, `Esc` closes panels.
- Build screenshots can be added by clicking, drag-and-drop, or pasting while an item is open.
