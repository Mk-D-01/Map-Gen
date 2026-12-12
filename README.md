# Map-Gen

Build 2D tile-based levels from **your own assets**.

You supply a tileset; Map-Gen slices it, lets you assign autotiling rules
(bitmask IDs) to each tile, generates a level layout, and paints that layout
with your tiles.

> Status: being rebuilt. The tech stack for the new version is not decided yet;
> what is here now is the reference material carried over from the old version.

## What's in the repo

| Path | What it is |
|---|---|
| `bitmask/` | Prototype tileset tool (Flask): slice a tileset, assign 4-bit autotile IDs (N=1, E=2, S=4, W=8 → 0–15), paint a generated grid with them. The algorithm itself is `bitmask/autotile.py` (4- or 8-neighbour / 47-tile blob, configurable tile size). |
| `web/` | Browser demos of layout algorithms (cellular automata, BSP, Perlin noise, Moore neighbourhood, spatial grid/hash). Reference for the layout stage. |
| `assets/1/` | Sample asset pack for testing (Tiny Swords free pack — third-party; check its licence before redistributing). PNGs are git-ignored. |

## Running the current prototypes

```bash
# Bitmask tool
pip install -r requirements.txt
python bitmask/app.py        # http://localhost:5000

# Bitmask algorithm tests (stdlib only)
python -m unittest discover bitmask

# Algorithm demos (static)
cd web && python -m http.server 8000   # http://localhost:8000
```
