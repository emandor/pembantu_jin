# Network PKT Topology Skill

## When to Use

Use this skill when the user wants to create, validate, or inspect Cisco Packet Tracer (.pkt) topology files — including device placement, link wiring, and layout generation.

## Setup

```python
import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

from core.pkt.schema import (
    Device, Link, Topology,
    DEVICE_CATALOG, PORT_MAP,
    get_ports, get_available_port,
    validate_device, validate_link,
)
from core.pkt.layout import (
    auto_layout,
    star_layout, linear_layout, hierarchical_layout, mesh_layout, grid_layout,
)
```

## Available Templates

| Template | Function | Use Case |
|----------|----------|----------|
| `star` | `star_layout(center, spokes, ...)` | Hub-and-spoke (router + hosts) |
| `linear` | `linear_layout(names, ...)` | Daisy-chain or serial links |
| `hierarchical` | `hierarchical_layout(layers, ...)` | Core/distribution/access tiers |
| `mesh` | `mesh_layout(names, ...)` | Full/partial mesh between routers |
| `grid` | `grid_layout(names, cols=4, ...)` | Data-center pod style |

Use `auto_layout(topology_type, device_names, **kwargs)` to dispatch by name.

## Device Catalog

Routers: `1841`, `2811`, `2911`, `4331`
Switches: `2950-24`, `2960-24TT`, `3560-24PS`
End devices: `PC`, `Laptop`, `Server`
Other: `Hub-PT`, `Cloud-PT`, `AccessPoint-PT`, `WirelessRouter-PT`

Query ports: `get_ports("2911")` → list of interface names.

## Quick Example

```python
# Build a star topology: one router + 4 PCs
devices = [
    Device(type="Router", model="2911", name="R1", x=0, y=0),
    *[Device(type="PC", model="PC", name=f"PC{i}", x=0, y=0) for i in range(1, 5)],
]
names = [d.name for d in devices]
positions = auto_layout("star", names)
for d in devices:
    d.x, d.y = positions[d.name]

links = [
    Link(from_device="R1", from_port=f"GigabitEthernet0/{i}", to_device=f"PC{i+1}", to_port="FastEthernet0")
    for i in range(4)
]
topo = Topology(devices=devices, links=links, name="Star Demo")

# Validate
for d in devices:
    errors = validate_device(d)
    if errors:
        print(f"{d.name}: {errors}")
for lk in links:
    errors = validate_link(lk, topo)
    if errors:
        print(f"Link: {errors}")
```
