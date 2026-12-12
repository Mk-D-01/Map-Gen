"""Run with:  python -m unittest discover bitmask"""

import unittest

from autotile import (
    BLOB47_INDEX, BLOB47_MASKS, AutotileConfig, E, N, NE, S, SE, W,
    atlas_columns, atlas_rect, bitmask_grid, compute_mask, tile_grid,
)

FOUR = AutotileConfig(neighbourhood=4)
EIGHT = AutotileConfig(neighbourhood=8)


class FourNeighbour(unittest.TestCase):
    def test_single_cell_is_isolated(self):
        self.assertEqual(bitmask_grid([[1]]), [[0]])

    def test_empty_cells_are_none(self):
        self.assertEqual(bitmask_grid([[0, 1]]), [[None, 0]])

    def test_horizontal_strip(self):
        self.assertEqual(bitmask_grid([[1, 1, 1]]), [[E, E | W, W]])

    def test_plus_shape(self):
        grid = [
            [0, 1, 0],
            [1, 1, 1],
            [0, 1, 0],
        ]
        masks = bitmask_grid(grid, FOUR)
        self.assertEqual(masks[1][1], N | E | S | W)  # 15
        self.assertEqual(masks[0][1], S)
        self.assertEqual(masks[1][0], E)
        self.assertEqual(masks[0][0], None)

    def test_matches_old_prototype_convention(self):
        # README: N=1, E=2, S=4, W=8
        self.assertEqual((N, E, S, W), (1, 2, 4, 8))

    def test_four_mode_ignores_corners(self):
        full = [[1] * 3 for _ in range(3)]
        self.assertEqual(compute_mask(full, 1, 1, FOUR), 15)


class EightNeighbour(unittest.TestCase):
    def test_full_block_centre_has_all_bits(self):
        full = [[1] * 3 for _ in range(3)]
        self.assertEqual(compute_mask(full, 1, 1, EIGHT), 255)

    def test_corner_of_block(self):
        full = [[1] * 3 for _ in range(3)]
        # top-left cell: neighbours E, S and the SE diagonal
        self.assertEqual(compute_mask(full, 0, 0, EIGHT), E | S | SE)

    def test_corner_dropped_without_both_edges(self):
        # diagonal only: NE cell is set but N and E are empty -> no corner bit
        grid = [
            [0, 1],
            [1, 0],
        ]
        self.assertEqual(compute_mask(grid, 0, 1, EIGHT), 0)

    def test_inner_corner_missing(self):
        # 3x3 block with the NE cell removed: centre has all but NE
        grid = [
            [1, 1, 0],
            [1, 1, 1],
            [1, 1, 1],
        ]
        self.assertEqual(compute_mask(grid, 1, 1, EIGHT), 255 & ~NE)

    def test_no_corners_equals_four_bit_mask(self):
        grid = [
            [0, 1, 0],
            [1, 1, 1],
            [0, 1, 0],
        ]
        self.assertEqual(compute_mask(grid, 1, 1, EIGHT), 15)

    def test_blob_has_47_tiles(self):
        self.assertEqual(len(BLOB47_MASKS), 47)
        self.assertEqual(sorted(BLOB47_INDEX.values()), list(range(47)))
        self.assertIn(0, BLOB47_INDEX)
        self.assertIn(255, BLOB47_INDEX)
        self.assertNotIn(NE, BLOB47_INDEX)  # corner without its edges

    def test_every_produced_mask_is_a_blob_mask(self):
        import itertools
        for bits in itertools.product((0, 1), repeat=9):
            grid = [list(bits[0:3]), list(bits[3:6]), list(bits[6:9])]
            mask = compute_mask(grid, 1, 1, EIGHT)
            if mask is not None:
                self.assertIn(mask, BLOB47_INDEX)


class Options(unittest.TestCase):
    def test_edge_is_solid(self):
        cfg = AutotileConfig(neighbourhood=8, edge_is_solid=True)
        self.assertEqual(bitmask_grid([[1]], cfg), [[255]])
        self.assertEqual(bitmask_grid([[1]], AutotileConfig(edge_is_solid=True)), [[15]])

    def test_specific_terrain_in_multi_terrain_grid(self):
        grid = [[2, 2, 1]]
        cfg = AutotileConfig(terrain=2)
        self.assertEqual(bitmask_grid(grid, cfg), [[E, W, None]])

    def test_ragged_grid_rejected(self):
        with self.assertRaises(ValueError):
            bitmask_grid([[1, 1], [1]])

    def test_bad_neighbourhood_rejected(self):
        with self.assertRaises(ValueError):
            AutotileConfig(neighbourhood=6)

    def test_empty_grid(self):
        self.assertEqual(bitmask_grid([]), [])

    def test_tile_grid_mapping(self):
        masks = [[None, 0, 15]]
        self.assertEqual(tile_grid(masks, {0: "a"}, default="-"), [["-", "a", "-"]])


class Atlas(unittest.TestCase):
    def test_rect_plain(self):
        cfg = AutotileConfig(tile_width=64, tile_height=64)
        self.assertEqual(atlas_rect(0, 4, cfg), (0, 0, 64, 64))
        self.assertEqual(atlas_rect(5, 4, cfg), (64, 64, 64, 64))

    def test_rect_with_margin_and_spacing(self):
        cfg = AutotileConfig(tile_width=16, tile_height=32, margin=2, spacing=1)
        # index 3 in 2 columns -> col 1, row 1
        self.assertEqual(atlas_rect(3, 2, cfg), (2 + 17, 2 + 33, 16, 32))

    def test_columns(self):
        self.assertEqual(atlas_columns(256, AutotileConfig(tile_width=64)), 4)
        cfg = AutotileConfig(tile_width=16, margin=2, spacing=1)
        # 2 + 16 + 1 + 16 + 1 + 16 + 2 = 54 px -> 3 columns
        self.assertEqual(atlas_columns(54, cfg), 3)


if __name__ == "__main__":
    unittest.main()
