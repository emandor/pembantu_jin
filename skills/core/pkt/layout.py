"""Coordinate layout engines for Cisco Packet Tracer topologies.

Provides functions that calculate (x, y) positions for network devices
on a 2000×1500 canvas used by Packet Tracer .pkt files.
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Canvas and device constants
# ---------------------------------------------------------------------------
CANVAS_WIDTH: int = 2000
CANVAS_HEIGHT: int = 1500
DEVICE_SIZE: int = 60
MIN_SPACING: int = 150


# ---------------------------------------------------------------------------
# Layout functions
# ---------------------------------------------------------------------------

def star_layout(
    center_name: str,
    spoke_names: list[str],
    center_x: float = 500,
    center_y: float = 400,
    radius: float = 250,
) -> dict[str, tuple[float, float]]:
    """Arrange devices in a star (hub-and-spoke) pattern.

    The *center_name* device is placed at (*center_x*, *center_y*) and the
    *spoke_names* devices are evenly distributed around it at the given
    *radius*.
    """
    positions: dict[str, tuple[float, float]] = {center_name: (center_x, center_y)}
    count = len(spoke_names)
    for i, name in enumerate(spoke_names):
        angle = 2 * math.pi * i / count - math.pi / 2  # start at top
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        positions[name] = (x, y)
    return positions


def linear_layout(
    device_names: list[str],
    start_x: float = 200,
    start_y: float = 400,
    spacing: float = 200,
    direction: str = "horizontal",
) -> dict[str, tuple[float, float]]:
    """Arrange devices in a straight line.

    *direction* may be ``"horizontal"`` (increment x) or ``"vertical"``
    (increment y).
    """
    positions: dict[str, tuple[float, float]] = {}
    for i, name in enumerate(device_names):
        if direction == "horizontal":
            positions[name] = (start_x + i * spacing, start_y)
        else:
            positions[name] = (start_x, start_y + i * spacing)
    return positions


def hierarchical_layout(
    layers: dict[str, list[str]],
    layer_y: dict[str, float] | None = None,
) -> dict[str, tuple[float, float]]:
    """Arrange devices in horizontal layers (e.g. core / distribution / access).

    *layers* maps a layer name to its device list.  *layer_y* optionally
    overrides the vertical position of each layer.  The defaults are::

        core=100, distribution=300, access=500, endpoints=700

    Devices within a layer are centered horizontally on the canvas with
    ``MIN_SPACING`` between them.
    """
    default_y: dict[str, float] = {
        "core": 100,
        "distribution": 300,
        "access": 500,
        "endpoints": 700,
    }
    if layer_y is None:
        layer_y = default_y
    else:
        merged = dict(default_y)
        merged.update(layer_y)
        layer_y = merged

    positions: dict[str, tuple[float, float]] = {}
    for layer_name, devices in layers.items():
        y = layer_y.get(layer_name, 500)
        count = len(devices)
        if count == 0:
            continue
        total_width = (count - 1) * MIN_SPACING
        left_x = (CANVAS_WIDTH - total_width) / 2
        for i, name in enumerate(devices):
            positions[name] = (left_x + i * MIN_SPACING, y)
    return positions


def mesh_layout(
    device_names: list[str],
    center_x: float = 1000,
    center_y: float = 750,
    radius: float = 400,
) -> dict[str, tuple[float, float]]:
    """Arrange devices in a circle for full or partial mesh topologies."""
    positions: dict[str, tuple[float, float]] = {}
    count = len(device_names)
    for i, name in enumerate(device_names):
        angle = 2 * math.pi * i / count - math.pi / 2
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        positions[name] = (x, y)
    return positions


def grid_layout(
    device_names: list[str],
    cols: int = 4,
    start_x: float = 200,
    start_y: float = 200,
    spacing: float = 200,
) -> dict[str, tuple[float, float]]:
    """Arrange devices in a grid with *cols* columns."""
    positions: dict[str, tuple[float, float]] = {}
    for i, name in enumerate(device_names):
        row, col = divmod(i, cols)
        positions[name] = (start_x + col * spacing, start_y + row * spacing)
    return positions


# ---------------------------------------------------------------------------
# Auto-layout dispatcher
# ---------------------------------------------------------------------------

def auto_layout(
    topology_type: str,
    device_names: list[str],
    **kwargs: object,
) -> dict[str, tuple[float, float]]:
    """Route to the appropriate layout function based on *topology_type*.

    Supported types: ``"star"``, ``"linear"``, ``"hierarchical"``,
    ``"mesh"``, ``"grid"``.

    Extra *kwargs* are forwarded to the chosen layout function.  For
    ``"star"`` the first device in *device_names* is used as the center.
    For ``"hierarchical"`` pass a *layers* kwarg (the positional
    *device_names* argument is ignored in that case).
    """
    topology_type = topology_type.lower()

    if topology_type == "star":
        center = device_names[0]
        spokes = device_names[1:]
        return star_layout(center, spokes, **kwargs)  # type: ignore[arg-type]

    if topology_type == "linear":
        return linear_layout(device_names, **kwargs)  # type: ignore[arg-type]

    if topology_type == "hierarchical":
        layers: dict[str, list[str]] = kwargs.pop("layers", {})  # type: ignore[assignment]
        return hierarchical_layout(layers, **kwargs)  # type: ignore[arg-type]

    if topology_type == "mesh":
        return mesh_layout(device_names, **kwargs)  # type: ignore[arg-type]

    if topology_type == "grid":
        return grid_layout(device_names, **kwargs)  # type: ignore[arg-type]

    raise ValueError(
        f"Unknown topology type {topology_type!r}. "
        f"Expected one of: star, linear, hierarchical, mesh, grid."
    )
