"""PKT schema module — data model for Cisco Packet Tracer topologies.

Defines device types, models, port mappings, and validation helpers used by
the PKT topology generator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Core dataclasses
# ---------------------------------------------------------------------------

@dataclass
class Device:
    """A single device in a Packet Tracer topology."""

    type: str
    model: str
    name: str
    x: float
    y: float
    config: dict = field(default_factory=dict)


@dataclass
class Link:
    """A cable connecting two device ports."""

    from_device: str
    from_port: str
    to_device: str
    to_port: str


@dataclass
class Topology:
    """A complete Packet Tracer topology."""

    devices: list[Device]
    links: list[Link]
    name: Optional[str] = None
    description: Optional[str] = None


# ---------------------------------------------------------------------------
# Device catalog
# ---------------------------------------------------------------------------

DEVICE_CATALOG: dict[str, dict] = {
    # Routers
    "Router:1841":   {"type": "Router", "model": "1841",   "category": "Routers"},
    "Router:2811":   {"type": "Router", "model": "2811",   "category": "Routers"},
    "Router:2911":   {"type": "Router", "model": "2911",   "category": "Routers"},
    "Router:4331":   {"type": "Router", "model": "4331",   "category": "Routers"},
    # Switches
    "Switch:2950-24":    {"type": "Switch", "model": "2950-24",    "category": "Switches"},
    "Switch:2960-24TT":  {"type": "Switch", "model": "2960-24TT",  "category": "Switches"},
    "Switch:3560-24PS":  {"type": "Switch", "model": "3560-24PS",  "category": "Switches"},
    # End devices
    "PC:PC":             {"type": "PC",     "model": "PC",     "category": "PCs"},
    "Laptop:Laptop":     {"type": "Laptop", "model": "Laptop", "category": "Laptops"},
    "Server:Server":     {"type": "Server", "model": "Server", "category": "Servers"},
    # Hubs
    "Hub:Hub-PT":        {"type": "Hub", "model": "Hub-PT", "category": "Hubs"},
    # Clouds
    "Cloud:Cloud-PT":    {"type": "Cloud", "model": "Cloud-PT", "category": "Clouds"},
    # Wireless
    "Wireless:AccessPoint-PT":    {"type": "Wireless", "model": "AccessPoint-PT",    "category": "Wireless"},
    "Wireless:WirelessRouter-PT": {"type": "Wireless", "model": "WirelessRouter-PT", "category": "Wireless"},
}


# ---------------------------------------------------------------------------
# Port map
# ---------------------------------------------------------------------------

def _fe_range(start: int, end: int) -> list[str]:
    """Generate FastEthernet0/{start} … FastEthernet0/{end}."""
    return [f"FastEthernet0/{i}" for i in range(start, end + 1)]


def _ge_range(start: int, end: int) -> list[str]:
    """Generate GigabitEthernet0/{start} … GigabitEthernet0/{end}."""
    return [f"GigabitEthernet0/{i}" for i in range(start, end + 1)]


PORT_MAP: dict[str, list[str]] = {
    # Routers
    "2911": [
        "GigabitEthernet0/0", "GigabitEthernet0/1", "GigabitEthernet0/2",
        "Serial0/0/0", "Serial0/0/1",
    ],
    "2811": [
        "FastEthernet0/0", "FastEthernet0/1",
        "Serial0/0/0", "Serial0/0/1",
    ],
    "1841": [
        "FastEthernet0/0", "FastEthernet0/1",
        "Serial0/0/0", "Serial0/0/1",
    ],
    "4331": [
        "GigabitEthernet0/0/0", "GigabitEthernet0/0/1", "GigabitEthernet0/0/2",
        "Serial0/1/0", "Serial0/1/1",
    ],
    # Switches
    "2960-24TT": [
        "GigabitEthernet0/1", "GigabitEthernet0/2",
        *_fe_range(1, 24),
    ],
    "2950-24": _fe_range(1, 24),
    "3560-24PS": _ge_range(1, 24),
    # End devices
    "PC":     ["FastEthernet0"],
    "Laptop": ["FastEthernet0"],
    "Server": ["FastEthernet0"],
    # Hubs
    "Hub-PT": [f"Port{i}" for i in range(6)],
    # Clouds
    "Cloud-PT": [f"Ethernet{i}" for i in range(6)],
    # Wireless
    "AccessPoint-PT":    ["Port0"],
    "WirelessRouter-PT": ["Internet", "Ethernet1", "Ethernet2", "Ethernet3", "Ethernet4"],
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def get_ports(model: str) -> list[str]:
    """Return the list of valid port names for *model*.

    Returns an empty list when the model is unknown.
    """
    return list(PORT_MAP.get(model, []))


def get_available_port(model: str, used_ports: set[str]) -> str | None:
    """Return the first unused port for *model*, or ``None`` if all are taken."""
    for port in PORT_MAP.get(model, []):
        if port not in used_ports:
            return port
    return None


def validate_device(device: Device) -> list[str]:
    """Validate a single device and return a list of error strings (empty if valid)."""
    errors: list[str] = []

    catalog_key = f"{device.type}:{device.model}"
    if catalog_key not in DEVICE_CATALOG:
        errors.append(
            f"Unknown device type/model combination: {device.type}:{device.model}"
        )

    if device.model not in PORT_MAP:
        errors.append(f"No port mapping found for model: {device.model}")

    if not device.name:
        errors.append("Device name must not be empty")

    return errors


def validate_link(link: Link, topology: Topology) -> list[str]:
    """Validate a link against *topology* devices and their ports."""
    errors: list[str] = []
    device_map: dict[str, Device] = {d.name: d for d in topology.devices}

    # Check endpoints exist
    for label, dev_name, port_name in [
        ("from", link.from_device, link.from_port),
        ("to", link.to_device, link.to_port),
    ]:
        device = device_map.get(dev_name)
        if device is None:
            errors.append(f"{label}_device '{dev_name}' not found in topology")
            continue
        valid_ports = PORT_MAP.get(device.model, [])
        if port_name not in valid_ports:
            errors.append(
                f"Port '{port_name}' is not valid for {device.model} "
                f"(device '{dev_name}')"
            )

    return errors
