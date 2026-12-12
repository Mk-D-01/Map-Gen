"""Autotile bitmasking for 2D tile maps.

Turns a grid of terrain cells into a grid of bitmask values; each value says
which neighbours of a cell are the same terrain, and so which tile variant
(edge, corner, interior, ...) should be drawn there.

Bit layout (shared by both modes, so a 4-bit mask is also a valid 8-bit mask
with no corners set):

    NW=128  N=1  NE=16
     W=8    .     E=2
    SW=64   S=4  SE=32

* ``neighbourhood=4``  -> only N/E/S/W are checked, masks are 0..15 (16 tiles).
* ``neighbourhood=8``  -> corners are checked too. A corner bit is kept only if
  both edges next to it are set (e.g. NE needs N and E); otherwise the corner
  is invisible in the art anyway. This leaves 47 distinct masks, the standard
  "blob" tileset. ``BLOB47_INDEX`` maps each one to a tile index 0..46.

Pure Python, no dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

N, E, S, W = 1, 2, 4, 8
NE, SE, SW, NW = 16, 32, 64, 128

# (bit, dx, dy) with y growing downwards, as in a row-major grid.
_EDGES = ((N, 0, -1), (E, 1, 0), (S, 0, 1), (W, -1, 0))
# (corner bit, dx, dy, the two edge bits it depends on)
_CORNERS = (
    (NE, 1, -1, N | E),
    (SE, 1, 1, S | E),
    (SW, -1, 1, S | W),
    (NW, -1, -1, N | W),
)

Grid = Sequence[Sequence[Any]]
MaskGrid = List[List[Optional[int]]]


@dataclass(frozen=True)
class AutotileConfig:
    """Settings for bitmasking a grid and for locating tiles in an atlas.

    neighbourhood:  4 (16 variants) or 8 (47 "blob" variants).
    edge_is_solid:  how cells outside the grid count. False (default) draws a
                    border around terrain touching the map edge; True lets
                    terrain run off the map seamlessly.
    terrain:        cell value treated as "this terrain". None means any truthy
                    value. Use it to mask one terrain of a multi-terrain grid.
    tile_width/tile_height:   size of one tile in the source image, in px.
    spacing:        gap between tiles in the source image, in px.
    margin:         border around the whole source image, in px.
    """

    neighbourhood: int = 4
    edge_is_solid: bool = False
    terrain: Any = None
    tile_width: int = 16
    tile_height: int = 16
    spacing: int = 0
    margin: int = 0

    def __post_init__(self) -> None:
        if self.neighbourhood not in (4, 8):
            raise ValueError("neighbourhood must be 4 or 8")
        if self.tile_width <= 0 or self.tile_height <= 0:
            raise ValueError("tile_width and tile_height must be positive")
        if self.spacing < 0 or self.margin < 0:
            raise ValueError("spacing and margin cannot be negative")


def _matcher(terrain: Any) -> Callable[[Any], bool]:
    if terrain is None:
        return bool
    return lambda cell: cell == terrain


def _validate(grid: Grid) -> Tuple[int, int]:
    height = len(grid)
    width = len(grid[0]) if height else 0
    if any(len(row) != width for row in grid):
        raise ValueError("grid rows must all have the same length")
    return width, height


def compute_mask(grid: Grid, x: int, y: int,
                 config: AutotileConfig = AutotileConfig()) -> Optional[int]:
    """Bitmask for cell (x, y), or None if that cell is not the terrain."""
    width, height = _validate(grid)
    return _mask_at(grid, x, y, width, height, config, _matcher(config.terrain))


def _mask_at(grid: Grid, x: int, y: int, width: int, height: int,
             config: AutotileConfig, matches: Callable[[Any], bool]) -> Optional[int]:
    if not matches(grid[y][x]):
        return None

    def solid(nx: int, ny: int) -> bool:
        if 0 <= nx < width and 0 <= ny < height:
            return matches(grid[ny][nx])
        return config.edge_is_solid

    mask = 0
    for bit, dx, dy in _EDGES:
        if solid(x + dx, y + dy):
            mask |= bit
    if config.neighbourhood == 8:
        for bit, dx, dy, needs in _CORNERS:
            if mask & needs == needs and solid(x + dx, y + dy):
                mask |= bit
    return mask


def bitmask_grid(grid: Grid, config: AutotileConfig = AutotileConfig()) -> MaskGrid:
    """Return a grid the same shape as ``grid`` holding each cell's mask.

    Cells that are not the terrain get None.
    """
    width, height = _validate(grid)
    matches = _matcher(config.terrain)
    return [
        [_mask_at(grid, x, y, width, height, config, matches) for x in range(width)]
        for y in range(height)
    ]


def _blob47_masks() -> List[int]:
    masks = set()
    for edges in range(16):
        for corners in range(16):
            mask = edges
            for i, (bit, _dx, _dy, needs) in enumerate(_CORNERS):
                if corners >> i & 1 and edges & needs == needs:
                    mask |= bit
            masks.add(mask)
    return sorted(masks)


BLOB47_MASKS: Tuple[int, ...] = tuple(_blob47_masks())
"""The 47 masks that ``neighbourhood=8`` can produce, in ascending order."""

BLOB47_INDEX: Dict[int, int] = {mask: i for i, mask in enumerate(BLOB47_MASKS)}
"""Maps an 8-neighbour mask to a dense tile index 0..46."""


def tile_grid(masks: MaskGrid, mapping: Dict[int, Any],
              default: Any = None) -> List[List[Any]]:
    """Replace each mask with ``mapping[mask]`` (e.g. a tile index in your atlas).

    None cells and masks missing from ``mapping`` become ``default``.
    """
    return [
        [default if m is None else mapping.get(m, default) for m in row]
        for row in masks
    ]


def atlas_rect(index: int, columns: int,
               config: AutotileConfig = AutotileConfig()) -> Tuple[int, int, int, int]:
    """Pixel rectangle (x, y, w, h) of tile ``index`` in a tileset image.

    Tiles are counted left to right, top to bottom, ``columns`` per row.
    """
    if index < 0 or columns <= 0:
        raise ValueError("index must be >= 0 and columns > 0")
    col, row = index % columns, index // columns
    x = config.margin + col * (config.tile_width + config.spacing)
    y = config.margin + row * (config.tile_height + config.spacing)
    return x, y, config.tile_width, config.tile_height


def atlas_columns(image_width: int, config: AutotileConfig = AutotileConfig()) -> int:
    """How many tile columns fit in a tileset image ``image_width`` px wide."""
    usable = image_width - 2 * config.margin + config.spacing
    return max(0, usable // (config.tile_width + config.spacing))
