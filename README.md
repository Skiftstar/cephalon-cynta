# AI Usage
> [!WARNING]
> The Scanners and the Webpage is currently written by Claude, as well as the data pull from https://github.com/wfcd/warframe-items

> The Go backend is written by me (with exception of above mentioned wfdata pull), I'm working on making an own version of the webpage myself as well in Next.JS or Vue (not decided yet lol)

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
Explanation of how to set up the scanners, etc is by Claude.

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

Needs `spectacle`, `xdotool` and `tesseract`. English OCR data is loaded from `./tessdata/eng.traineddata`
(or install `tesseract-data-eng` system-wide).

On first run the list of masterable item names is downloaded from api.warframestat.us into
`item_names.json` (refresh with `--update-names`). OCR results are snapped to these names, which fixes
misreads of the faint greyed-out tiles. Names not in the list (e.g. Amps) are kept as read.

**KDE prompt:** the first time xdotool scrolls, Plasma shows *"xdotool is asking to control input
devices"* — click **Always allow**, otherwise the first scroll is blocked and the popup covers tiles.

## Usage

1. Open the equipment screen in Warframe, scrolled to the top.
2. `.venv/bin/python scanner.py` – first run asks you to drag a box over the grid (saved to `config.json`;
   redo with `--select`). Select the full width of all 8 columns.
3. Switch to Warframe during the 5 s countdown and leave the mouse alone until it finishes. Ctrl+C stops
   early and still saves the results.

Useful flags: `--scrolls 2`, `--settle 0.6`, `--scroll-backend ydotool`, `--debug` (saves annotated
screenshots to `debug/`), `--from-images a.png b.png` (parse saved screenshots only).

Test: `.venv/bin/python scanner.py --from-images tests/sample.png`

### Prime parts

1. Open **Inventory → Prime Parts** in Warframe, scrolled to the top.
2. `.venv/bin/python prime_scanner.py` – first run asks for its own region (saved as `prime_region` in
   `config.json`; redo with `--select`). Drag over the whole tile grid.
3. Switch to Warframe during the countdown. It scrolls 3 ticks per page (`--scrolls`) until the list stops moving.

Writes `output/prime_parts.json` (part name → count; tiles without a count badge count as 1). Needs
`data/items.json` from the website for the list of prime part names. `-v` prints every tile, `--debug`
saves annotated pages, `--from-images` parses saved screenshots.

On the website, click the **Arsenal** title (top left) to switch to **Prime Sets**: complete sets,
partial sets with missing parts, spare parts and their ducat value. Reload the page after a new scan.

### Owned weapons (find sold weapons)

1. Open **Inventory → Weapons** in Warframe, scrolled to the top.
2. `.venv/bin/python weapon_scanner.py` – first run asks for its region (`weapon_region` in `config.json`;
   redo with `--select`). Scrolls like the prime scanner.
3. Prints every weapon marked **done** on the website that wasn't found in the inventory (sold / used up),
   grouped into primary / secondary / melee (companion, arch and Zaw/Kitgun weapons are ignored),
   plus weapons you own that aren't marked done yet.

Writes `output/weapons.json`. `--compare` re-runs the comparison after you changed statuses on the website.
Test: `.venv/bin/python weapon_scanner.py --from-images tests/arsenal_sample.png -v --out /tmp/w.json`

## Website

Needs Go 1.27+. One command starts the backend, which also serves the page:

```sh
./run.sh          # http://127.0.0.1:8080
./run.sh --open   # same, and opens it in the browser
```

The Go backend lives in `backend/` (chi router) and only listens on 127.0.0.1. `run.sh` starts it from
inside `backend/`, because its data paths (`../data`, `../web`, `../output`) are relative to that folder;
run `go run .` from there if you start it by hand. The old Python server is kept in `old/` for reference.

- **Item data** from [WFCD/warframe-items](https://github.com/WFCD/warframe-items) is cached in `data/items.json`
  together with each item's own picture in `data/img/` (no component/resource images). On a fresh checkout,
  click **Refresh data** once to download it; later refreshes only fetch missing images. The scanners also
  read `data/items.json` for their name lists.
- **Your inventory** lives in `data/inventory.json`: status, notes, owned parts checklist, wishlist/priority,
  build links, and build screenshots (stored in `data/uploads/`).
- **Import scan** (re-reading `output/*.json` after a new scan) is not implemented in the Go backend yet,
  so the button currently fails.
- Search matches item names; tick **locations** to search drop sources too (e.g. `lith a11`, `lephantis`).
  Filters/sort persist in the URL, so a filtered view can be bookmarked. `/` focuses search, `Esc` closes panels.
  Screenshots can be added by clicking, drag-and-drop, or pasting while an item is open.
