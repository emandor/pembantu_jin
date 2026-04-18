"""Validation module for Cisco Packet Tracer topologies.

Checks topology correctness (device catalog membership, coordinate bounds,
port validity, duplicate detection) before XML generation.
"""

from __future__ import annotations

from .layout import CANVAS_HEIGHT, CANVAS_WIDTH
from .schema import (
    DEVICE_CATALOG,
    PORT_MAP,
    Topology,
)


# ---------------------------------------------------------------------------
# Individual check helpers
# ---------------------------------------------------------------------------

def _check_device_catalog(topology: Topology) -> list[str]:
    """Ensure every device has a valid type+model in DEVICE_CATALOG."""
    errors: list[str] = []
    for dev in topology.devices:
        key = f"{dev.type}:{dev.model}"
        if key not in DEVICE_CATALOG:
            errors.append(
                f"Device '{dev.name}': unknown type/model '{key}'"
            )
    return errors


def _check_duplicate_names(topology: Topology) -> list[str]:
    """Detect duplicate device names."""
    seen: dict[str, int] = {}
    for dev in topology.devices:
        seen[dev.name] = seen.get(dev.name, 0) + 1
    return [
        f"Duplicate device name '{name}' (appears {count} times)"
        for name, count in seen.items()
        if count > 1
    ]


def _check_coordinate_bounds(topology: Topology) -> list[str]:
    """Verify all device coordinates are within the canvas."""
    errors: list[str] = []
    for dev in topology.devices:
        if not (0 <= dev.x <= CANVAS_WIDTH):
            errors.append(
                f"Device '{dev.name}': x={dev.x} out of bounds [0, {CANVAS_WIDTH}]"
            )
        if not (0 <= dev.y <= CANVAS_HEIGHT):
            errors.append(
                f"Device '{dev.name}': y={dev.y} out of bounds [0, {CANVAS_HEIGHT}]"
            )
    return errors


def _check_link_devices(topology: Topology) -> list[str]:
    """Ensure all link endpoints reference existing devices."""
    device_names = {dev.name for dev in topology.devices}
    errors: list[str] = []
    for link in topology.links:
        if link.from_device not in device_names:
            errors.append(
                f"Link references unknown from_device '{link.from_device}'"
            )
        if link.to_device not in device_names:
            errors.append(
                f"Link references unknown to_device '{link.to_device}'"
            )
    return errors


def _check_link_ports(topology: Topology) -> list[str]:
    """Validate that link ports exist on the referenced device models."""
    device_map = {dev.name: dev for dev in topology.devices}
    errors: list[str] = []
    for link in topology.links:
        for dev_name, port_name in [
            (link.from_device, link.from_port),
            (link.to_device, link.to_port),
        ]:
            dev = device_map.get(dev_name)
            if dev is None:
                continue  # already caught by _check_link_devices
            valid_ports = PORT_MAP.get(dev.model, [])
            if port_name not in valid_ports:
                errors.append(
                    f"Port '{port_name}' invalid for model '{dev.model}' "
                    f"on device '{dev_name}'"
                )
    return errors


def _check_port_reuse(topology: Topology) -> list[str]:
    """Detect a port being used more than once on the same device."""
    usage: dict[str, set[str]] = {}
    duplicates: list[str] = []
    for link in topology.links:
        for dev_name, port_name in [
            (link.from_device, link.from_port),
            (link.to_device, link.to_port),
        ]:
            key = f"{dev_name}:{port_name}"
            used = usage.setdefault(dev_name, set())
            if port_name in used:
                duplicates.append(
                    f"Port '{port_name}' used multiple times on device '{dev_name}'"
                )
            else:
                used.add(port_name)
    return duplicates


def _check_duplicate_links(topology: Topology) -> list[str]:
    """Detect duplicate links (same endpoints in either direction)."""
    seen: set[tuple[str, str, str, str]] = set()
    errors: list[str] = []
    for link in topology.links:
        forward = (link.from_device, link.from_port, link.to_device, link.to_port)
        reverse = (link.to_device, link.to_port, link.from_device, link.from_port)
        if forward in seen or reverse in seen:
            errors.append(
                f"Duplicate link: {link.from_device}:{link.from_port} <-> "
                f"{link.to_device}:{link.to_port}"
            )
        else:
            seen.add(forward)
    return errors


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_topology(topology: Topology) -> list[str]:
    """Run all validation checks and return a list of error strings.

    Returns an empty list when the topology is valid.
    """
    errors: list[str] = []
    errors.extend(_check_device_catalog(topology))
    errors.extend(_check_duplicate_names(topology))
    errors.extend(_check_coordinate_bounds(topology))
    errors.extend(_check_link_devices(topology))
    errors.extend(_check_link_ports(topology))
    errors.extend(_check_port_reuse(topology))
    errors.extend(_check_duplicate_links(topology))
    return errors


def validate_and_report(topology: Topology) -> str:
    """Return a human-readable validation report.

    The report starts with a summary line (PASS / FAIL with count) followed
    by numbered error details when the topology is invalid.
    """
    errors = validate_topology(topology)
    if not errors:
        return "✓ Topology validation PASSED — no errors found."

    lines = [f"✗ Topology validation FAILED — {len(errors)} error(s):"]
    for i, err in enumerate(errors, 1):
        lines.append(f"  {i}. {err}")
    return "\n".join(lines)
