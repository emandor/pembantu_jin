"""Generate markdown documentation from network topology data."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.pkt.schema import Device, Link, Topology  # noqa: F401


def generate_topology_doc(
    name: str,
    description: str,
    devices: list[dict],
    links: list[dict],
) -> str:
    """Return a complete markdown document describing a network topology.

    Parameters
    ----------
    name:
        Topology name used as the document title.
    description:
        Free-text description rendered below the title.
    devices:
        Each dict should contain at least ``name``, ``type``, ``model``.
        Optional keys: ``x``, ``y`` (used for the *Position* column).
    links:
        Each dict should contain ``from_device``, ``from_port``,
        ``to_device``, ``to_port``.
    """
    sections: list[str] = []

    # --- Title & description ---
    sections.append(f"# {name}\n")
    sections.append(f"{description}\n")

    # --- Device inventory table ---
    sections.append("## Device Inventory\n")
    sections.append("| Name | Type | Model | Position |")
    sections.append("|------|------|-------|----------|")
    for d in devices:
        x = d.get("x", 0)
        y = d.get("y", 0)
        sections.append(
            f"| {d.get('name', '')} "
            f"| {d.get('type', '')} "
            f"| {d.get('model', '')} "
            f"| ({x}, {y}) |"
        )
    sections.append("")

    # --- Connection table ---
    sections.append("## Connections\n")
    sections.append("| From Device:Port | To Device:Port |")
    sections.append("|------------------|----------------|")
    for lk in links:
        from_side = f"{lk.get('from_device', '')}:{lk.get('from_port', '')}"
        to_side = f"{lk.get('to_device', '')}:{lk.get('to_port', '')}"
        sections.append(f"| {from_side} | {to_side} |")
    sections.append("")

    # --- Summary statistics ---
    sections.append("## Summary\n")
    type_counts = Counter(d.get("type", "Unknown") for d in devices)
    for dtype, count in sorted(type_counts.items()):
        sections.append(f"- **{dtype}**: {count}")
    sections.append(f"- **Total devices**: {len(devices)}")
    sections.append(f"- **Total links**: {len(links)}")
    sections.append("")

    return "\n".join(sections)


def generate_topology_summary(devices: list[dict], links: list[dict]) -> str:
    """Return a brief one-paragraph summary of the topology."""
    type_counts = Counter(d.get("type", "Unknown") for d in devices)
    parts = [f"{count} {dtype}(s)" for dtype, count in sorted(type_counts.items())]
    device_breakdown = ", ".join(parts) if parts else "no devices"
    return (
        f"This topology contains {len(devices)} device(s) "
        f"({device_breakdown}) connected by {len(links)} link(s)."
    )
