"""Tests for core.pkt.layout — coordinate layout engines."""

import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

import math
import pytest
from core.pkt.layout import (
    star_layout, linear_layout, hierarchical_layout,
    mesh_layout, grid_layout, auto_layout,
    CANVAS_WIDTH, MIN_SPACING,
)


# ---------------------------------------------------------------------------
# star_layout
# ---------------------------------------------------------------------------

class TestStarLayout:
    def test_center_position(self):
        pos = star_layout("C", ["S1", "S2", "S3"], center_x=500, center_y=400, radius=250)
        assert pos["C"] == (500, 400)

    def test_spoke_count(self):
        spokes = ["S1", "S2", "S3", "S4"]
        pos = star_layout("C", spokes)
        assert len(pos) == 5  # center + 4 spokes

    def test_spokes_at_correct_radius(self):
        cx, cy, r = 500, 400, 250
        pos = star_layout("C", ["S1", "S2"], center_x=cx, center_y=cy, radius=r)
        for name in ["S1", "S2"]:
            x, y = pos[name]
            dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            assert abs(dist - r) < 1e-9

    def test_first_spoke_at_top(self):
        pos = star_layout("C", ["S1"], center_x=500, center_y=400, radius=250)
        # angle = -pi/2 → top → x=center, y=center-radius
        assert abs(pos["S1"][0] - 500) < 1e-9
        assert abs(pos["S1"][1] - 150) < 1e-9


# ---------------------------------------------------------------------------
# linear_layout
# ---------------------------------------------------------------------------

class TestLinearLayout:
    def test_horizontal(self):
        pos = linear_layout(["A", "B", "C"], start_x=200, start_y=400, spacing=200)
        assert pos["A"] == (200, 400)
        assert pos["B"] == (400, 400)
        assert pos["C"] == (600, 400)

    def test_vertical(self):
        pos = linear_layout(["A", "B"], start_x=100, start_y=100, spacing=150, direction="vertical")
        assert pos["A"] == (100, 100)
        assert pos["B"] == (100, 250)

    def test_single_device(self):
        pos = linear_layout(["X"])
        assert "X" in pos


# ---------------------------------------------------------------------------
# hierarchical_layout
# ---------------------------------------------------------------------------

class TestHierarchicalLayout:
    def test_default_y_values(self):
        layers = {"core": ["C1"], "distribution": ["D1"], "access": ["A1"]}
        pos = hierarchical_layout(layers)
        assert pos["C1"][1] == 100
        assert pos["D1"][1] == 300
        assert pos["A1"][1] == 500

    def test_centered_horizontally(self):
        layers = {"core": ["C1", "C2"]}
        pos = hierarchical_layout(layers)
        total_width = (2 - 1) * MIN_SPACING
        expected_left = (CANVAS_WIDTH - total_width) / 2
        assert pos["C1"][0] == expected_left
        assert pos["C2"][0] == expected_left + MIN_SPACING

    def test_custom_layer_y(self):
        layers = {"core": ["C1"]}
        pos = hierarchical_layout(layers, layer_y={"core": 50})
        assert pos["C1"][1] == 50

    def test_unknown_layer_defaults_to_500(self):
        layers = {"custom_layer": ["X"]}
        pos = hierarchical_layout(layers)
        assert pos["X"][1] == 500

    def test_empty_layer_skipped(self):
        layers = {"core": [], "access": ["A1"]}
        pos = hierarchical_layout(layers)
        assert "A1" in pos
        assert len(pos) == 1


# ---------------------------------------------------------------------------
# mesh_layout
# ---------------------------------------------------------------------------

class TestMeshLayout:
    def test_all_at_correct_radius(self):
        cx, cy, r = 1000, 750, 400
        names = ["A", "B", "C", "D"]
        pos = mesh_layout(names, center_x=cx, center_y=cy, radius=r)
        for name in names:
            x, y = pos[name]
            dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            assert abs(dist - r) < 1e-9

    def test_count_matches(self):
        pos = mesh_layout(["A", "B", "C"])
        assert len(pos) == 3


# ---------------------------------------------------------------------------
# grid_layout
# ---------------------------------------------------------------------------

class TestGridLayout:
    def test_correct_positions(self):
        pos = grid_layout(["A", "B", "C", "D", "E"], cols=3, start_x=200, start_y=200, spacing=200)
        assert pos["A"] == (200, 200)
        assert pos["B"] == (400, 200)
        assert pos["C"] == (600, 200)
        assert pos["D"] == (200, 400)  # row 1, col 0
        assert pos["E"] == (400, 400)  # row 1, col 1

    def test_single_row(self):
        pos = grid_layout(["A", "B"], cols=5)
        assert pos["A"][1] == pos["B"][1]  # same row


# ---------------------------------------------------------------------------
# auto_layout dispatcher
# ---------------------------------------------------------------------------

class TestAutoLayout:
    def test_dispatches_star(self):
        pos = auto_layout("star", ["C", "S1", "S2"])
        assert "C" in pos and "S1" in pos and "S2" in pos

    def test_dispatches_linear(self):
        pos = auto_layout("linear", ["A", "B"])
        assert len(pos) == 2

    def test_dispatches_mesh(self):
        pos = auto_layout("mesh", ["A", "B", "C"])
        assert len(pos) == 3

    def test_dispatches_grid(self):
        pos = auto_layout("grid", ["A", "B", "C", "D"])
        assert len(pos) == 4

    def test_dispatches_hierarchical(self):
        pos = auto_layout("hierarchical", [], layers={"core": ["C1"]})
        assert "C1" in pos

    def test_case_insensitive(self):
        pos = auto_layout("STAR", ["C", "S1"])
        assert "C" in pos

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError, match="Unknown topology type"):
            auto_layout("banana", ["A"])
