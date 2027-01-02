# AI Usage

> [!WARNING]
> The Backend and Frontend are written by me. The Scanners are currently written by Claude, as well as the data pull from https://github.com/wfcd/warframe-items.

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

# Showcase

### Arsenal

All items with status, searchable and filterable by category, variant, wishlist and builds.

![Arsenal page showing mastered Prime items in a grid](assets/showcase/arsenal.png)

Sortable by wishlist priority:

![Arsenal page showing unfinished and not owned items, sorted by wishlist priority](assets/showcase/wishlist.png)

### Item details and builds

|                            Status, components and where they drop                            |                             Builds with tiers and screenshots                              |
| :------------------------------------------------------------------------------------------: | :----------------------------------------------------------------------------------------: |
| ![Details of Citrine Prime with its components and relics](assets/showcase/item-details.png) | ![Acceltra Prime build with screenshots of the mods and Riven](assets/showcase/builds.png) |

### Invasions

Currently active invasions with their rewards. You can also set up notifications for items you need.

I made this as a separate project a while ago ( https://github.com/Skiftstar/warframe-invasion-notifier ) and just ported it over to this one, seemed to fit in decently.

![Invasions page showing active invasions and their progress](assets/showcase/invasions.png)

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

The two scanners below also need `data/items.json`, see [First start](#first-start).

### Prime parts

1. Open **Inventory → Prime Parts** in Warframe, scrolled to the top.
2. `.venv/bin/python prime_scanner.py` – first run asks for its own region (saved as `prime_region` in
   `config.json`; redo with `--select`). Drag over the whole tile grid.
3. Switch to Warframe during the countdown. It scrolls 3 ticks per page (`--scrolls`) until the list stops moving.

Writes `output/prime_parts.json` (part name → count; tiles without a count badge count as 1). `-v` prints
every tile, `--debug` saves annotated pages, `--from-images` parses saved screenshots.

Only the [old website](#old-website) shows these results so far. Click its **Arsenal** title (top left) to
switch to **Prime Sets**: complete sets, partial sets with missing parts, spare parts and their ducat value.
Reload the page after a new scan.

### Owned weapons (find sold weapons)

1. Open **Inventory → Weapons** in Warframe, scrolled to the top.
2. `.venv/bin/python weapon_scanner.py` – first run asks for its region (`weapon_region` in `config.json`;
   redo with `--select`). Scrolls like the prime scanner.
3. Prints every weapon marked **done** on the website that wasn't found in the inventory (sold / used up),
   grouped into primary / secondary / melee (companion, arch and Zaw/Kitgun weapons are ignored),
   plus weapons you own that aren't marked done yet.

Writes `output/weapons.json`. `--compare` re-runs the comparison after you changed statuses on the website.

## Website

Needs Go 1.27.5+ and Node 22.18+ or 24.12+. One command starts both the backend and the frontend:

```sh
./run.sh          # frontend on http://localhost:5173, backend on http://localhost:8080
./run.sh --open   # same, and opens the frontend in the browser
```

Ctrl+C stops both. Frontend dependencies are installed automatically if `frontend/node_modules` is missing.

- **Backend** (`backend/`): Go with chi, only listens on 127.0.0.1. To start it by hand, run `go run .` from
  inside `backend/`, because its data paths (`../data`, `../output`) are relative to that folder.
- **Frontend** (`frontend/`): Vue, Vite and Tailwind. To start it by hand, run `npm run dev` inside
  `frontend/`. The backend address is set in `frontend/src/util/api.ts`.

The backend doesn't send CORS headers yet. If the page only shows an error, your browser is probably blocking
its requests to port 8080.

### First start

1. **Item data** comes from [WFCD/warframe-items](https://github.com/WFCD/warframe-items). The backend
   downloads it in the background on every start, so on the first start wait for it to finish and then reload
   the page. It writes `data/items.json` and the item pictures in `data/img/`, and only fetches missing pictures.

   ```sh
   curl http://localhost:8080/api/refresh           # check the progress
   curl -X POST http://localhost:8080/api/refresh   # update again without a restart
   ```

2. **Your inventory** lives in `data/inventory.json`. Run `scanner.py` once to create it, see [Usage](#usage).
   The website needs this file, and changes can only be saved for items that are in it.

### Features

- Search items by name (`/` or `Ctrl+K` focuses the search), filter them by status, category, variant, wishlist
  and builds, and sort them by name, wishlist priority or status. Filters are remembered in the browser.
- Click an item for its acquisition info, components with drop locations, and resources. There you can set its
  status and wishlist priority, tick off the parts you own and write notes.
- Add builds with a tier (Steel Path, Icebind, Levelcap), notes, links, screenshots and links to other builds.
  Screenshots (up to 20 MB) can be picked as files or pasted into the build you clicked last. They are stored in
  `data/uploads/`.

### Old website

The previous website, with a Python backend and a frontend both written by Claude, is on the
`old-frontend-backend-ai` branch. The new one covers the arsenal and invasions so far, while the old one also has:

- **Prime Sets**, based on the prime parts scan
- search by drop location and material
- progress stats per category
- a **Refresh data** button
- a grid/list switch and color themes

To use it, switch to that branch and start it with `./run.sh`; it then runs on http://127.0.0.1:8765:

```sh
git switch old-frontend-backend-ai
./run.sh
```

Both versions use the same files in `data/`, so don't run them at the same time.
