"""PKT XML generator for Cisco Packet Tracer topologies.

Builds XML from :class:`Topology` objects and compresses to ``.pkt`` format
using zlib.  Also provides convenience constructors for templates, dicts,
and quick layout-based topologies.
"""

from __future__ import annotations

import json
import pathlib
import xml.etree.ElementTree as ET
import zlib
from typing import Any

from .layout import auto_layout
from .schema import (
    Device,
    Link,
    Topology,
    get_available_port,
)
from .validator import validate_topology

_TEMPLATES_DIR = pathlib.Path(__file__).resolve().parent / "templates"


# ---------------------------------------------------------------------------
# Main generator class
# ---------------------------------------------------------------------------

class TopologyGenerator:
    """Build, validate, and serialise Packet Tracer topologies."""

    def __init__(self, name: str = "Topology", version: str = "7.0") -> None:
        self._name = name
        self._version = version
        self._topology = Topology(devices=[], links=[], name=name)

    # -- properties ---------------------------------------------------------

    @property
    def topology(self) -> Topology:
        """The underlying :class:`Topology` instance."""
        return self._topology

    # -- mutators -----------------------------------------------------------

    def add_device(self, device: Device) -> None:
        """Append a device to the topology."""
        self._topology.devices.append(device)

    def add_link(self, link: Link) -> None:
        """Append a link to the topology."""
        self._topology.links.append(link)

    # -- validation ---------------------------------------------------------

    def validate(self) -> list[str]:
        """Run all validators and return error strings (empty when valid)."""
        return validate_topology(self._topology)

    # -- XML generation -----------------------------------------------------

    def build_xml(self) -> str:
        """Generate a PKT-compatible XML string.

        Returns a UTF-8 XML document following the schema::

            <pktx version="7.0">
              <devices>
                <device type="..." model="..." name="..." x="..." y="..." />
              </devices>
              <links>
                <link fromDevice="..." fromPort="..." toDevice="..." toPort="..." />
              </links>
            </pktx>
        """
        root = ET.Element("pktx", version=self._version)

        devices_el = ET.SubElement(root, "devices")
        for dev in self._topology.devices:
            ET.SubElement(
                devices_el,
                "device",
                type=dev.type,
                model=dev.model,
                name=dev.name,
                x=str(dev.x),
                y=str(dev.y),
            )

        links_el = ET.SubElement(root, "links")
        for link in self._topology.links:
            ET.SubElement(
                links_el,
                "link",
                fromDevice=link.from_device,
                fromPort=link.from_port,
                toDevice=link.to_device,
                toPort=link.to_port,
            )

        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="unicode", xml_declaration=True)

    # -- persistence --------------------------------------------------------

    def save(self, filepath: str) -> None:
        """Validate, build XML, compress with zlib, and write to *filepath*.

        Raises :class:`ValueError` when validation fails.
        """
        errors = self.validate()
        if errors:
            raise ValueError(
                f"Topology has {len(errors)} validation error(s):\n"
                + "\n".join(f"  - {e}" for e in errors)
            )
        xml_bytes = self.build_xml().encode("utf-8")
        compressed = zlib.compress(xml_bytes, level=9)
        pathlib.Path(filepath).write_bytes(compressed)


# ---------------------------------------------------------------------------
# Convenience constructors
# ---------------------------------------------------------------------------

def from_template(template_name: str, **kwargs: Any) -> TopologyGenerator:
    """Load a JSON template from ``core/pkt/templates/`` and return a generator.

    The template file must contain a JSON object with ``"devices"`` and
    ``"links"`` keys.  Any extra *kwargs* are used to format string values
    inside the template (simple ``str.format_map`` substitution on the raw
    JSON text).
    """
    path = _TEMPLATES_DIR / f"{template_name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")

    raw = path.read_text(encoding="utf-8")
    if kwargs:
        raw = raw.format_map(kwargs)
    data: dict[str, Any] = json.loads(raw)
    return from_dict(data)


def from_dict(data: dict[str, Any]) -> TopologyGenerator:
    """Create a :class:`TopologyGenerator` from a plain dict.

    Expected structure::

        {
            "name": "...",           # optional
            "version": "7.0",       # optional
            "devices": [
                {"type": "Router", "model": "2911", "name": "R1", "x": 500, "y": 100},
                ...
            ],
            "links": [
                {"from_device": "R1", "from_port": "...", "to_device": "SW1", "to_port": "..."},
                ...
            ]
        }
    """
    name = data.get("name", "Topology")
    version = data.get("version", "7.0")
    gen = TopologyGenerator(name=name, version=version)

    for d in data.get("devices", []):
        gen.add_device(Device(
            type=d["type"],
            model=d["model"],
            name=d["name"],
            x=float(d.get("x", 0)),
            y=float(d.get("y", 0)),
            config=d.get("config", {}),
        ))

    for lk in data.get("links", []):
        gen.add_link(Link(
            from_device=lk["from_device"],
            from_port=lk["from_port"],
            to_device=lk["to_device"],
            to_port=lk["to_port"],
        ))

    return gen


def quick_topology(
    topology_type: str,
    device_specs: list[dict[str, Any]],
) -> TopologyGenerator:
    """Create a topology with automatic layout and default connections.

    *device_specs* is a list of dicts, each with at least ``type``, ``model``,
    and ``name`` keys.  Coordinates are computed via :func:`auto_layout` using
    *topology_type* (``"star"``, ``"linear"``, ``"mesh"``, ``"grid"``).

    Devices are connected sequentially (each device to the next) using the
    first available port on each device.
    """
    gen = TopologyGenerator(name=f"{topology_type.title()} Topology")

    # Build devices (coordinates assigned after layout)
    names = [spec["name"] for spec in device_specs]
    positions = auto_layout(topology_type, names)

    for spec in device_specs:
        x, y = positions[spec["name"]]
        gen.add_device(Device(
            type=spec["type"],
            model=spec["model"],
            name=spec["name"],
            x=x,
            y=y,
            config=spec.get("config", {}),
        ))

    # Auto-connect sequentially using available ports
    used_ports: dict[str, set[str]] = {spec["name"]: set() for spec in device_specs}
    for i in range(len(device_specs) - 1):
        a_spec = device_specs[i]
        b_spec = device_specs[i + 1]
        a_name, a_model = a_spec["name"], a_spec["model"]
        b_name, b_model = b_spec["name"], b_spec["model"]

        a_port = get_available_port(a_model, used_ports[a_name])
        b_port = get_available_port(b_model, used_ports[b_name])

        if a_port is None or b_port is None:
            continue  # skip if no ports available

        used_ports[a_name].add(a_port)
        used_ports[b_name].add(b_port)
        gen.add_link(Link(
            from_device=a_name,
            from_port=a_port,
            to_device=b_name,
            to_port=b_port,
        ))

    return gen
