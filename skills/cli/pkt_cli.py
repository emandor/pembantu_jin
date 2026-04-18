#!/usr/bin/env python3
"""CLI for Cisco Packet Tracer topology generation."""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.pkt.schema import (
    Device, Link, Topology,
    DEVICE_CATALOG, PORT_MAP,
    get_ports, validate_device, validate_link,
)
from core.pkt.layout import auto_layout


def cmd_template(args):
    """Generate a topology from a built-in template."""
    template = args.template
    output = args.output

    if template == "star":
        devices = [
            Device(type="Router", model="2911", name="R1", x=0, y=0),
            *[Device(type="PC", model="PC", name=f"PC{i}", x=0, y=0) for i in range(1, 5)],
        ]
        links = [
            Link(from_device="R1", from_port=f"GigabitEthernet0/{i}",
                 to_device=f"PC{i+1}", to_port="FastEthernet0")
            for i in range(3)
        ]
    elif template == "linear":
        devices = [
            Device(type="Router", model="2911", name=f"R{i}", x=0, y=0)
            for i in range(1, 4)
        ]
        links = [
            Link(from_device=f"R{i}", from_port="GigabitEthernet0/0",
                 to_device=f"R{i+1}", to_port="GigabitEthernet0/1")
            for i in range(1, 3)
        ]
    elif template == "hierarchical":
        devices = [
            Device(type="Router", model="2911", name="Core1", x=0, y=0),
            Device(type="Switch", model="3560-24PS", name="Dist1", x=0, y=0),
            Device(type="Switch", model="3560-24PS", name="Dist2", x=0, y=0),
            Device(type="Switch", model="2960-24TT", name="Acc1", x=0, y=0),
            Device(type="Switch", model="2960-24TT", name="Acc2", x=0, y=0),
        ]
        links = [
            Link(from_device="Core1", from_port="GigabitEthernet0/0",
                 to_device="Dist1", to_port="GigabitEthernet0/1"),
            Link(from_device="Core1", from_port="GigabitEthernet0/1",
                 to_device="Dist2", to_port="GigabitEthernet0/1"),
            Link(from_device="Dist1", from_port="GigabitEthernet0/2",
                 to_device="Acc1", to_port="GigabitEthernet0/1"),
            Link(from_device="Dist2", from_port="GigabitEthernet0/2",
                 to_device="Acc2", to_port="GigabitEthernet0/1"),
        ]
    elif template == "mesh":
        devices = [
            Device(type="Router", model="2911", name=f"R{i}", x=0, y=0)
            for i in range(1, 5)
        ]
        links = []
        port_idx = {}
        for i in range(len(devices)):
            for j in range(i + 1, len(devices)):
                pi = port_idx.get(devices[i].name, 0)
                pj = port_idx.get(devices[j].name, 0)
                links.append(Link(
                    from_device=devices[i].name,
                    from_port=f"GigabitEthernet0/{pi}",
                    to_device=devices[j].name,
                    to_port=f"GigabitEthernet0/{pj}",
                ))
                port_idx[devices[i].name] = pi + 1
                port_idx[devices[j].name] = pj + 1
    else:
        print(f"Error: Unknown template '{template}'", file=sys.stderr)
        sys.exit(1)

    names = [d.name for d in devices]
    try:
        positions = auto_layout(template, names)
    except ValueError as exc:
        print(f"Layout error: {exc}", file=sys.stderr)
        sys.exit(1)

    for d in devices:
        d.x, d.y = positions[d.name]

    topo = Topology(devices=devices, links=links, name=f"{template.title()} Topology")
    _write_topology(topo, output)


def cmd_from_json(args):
    """Load topology from a JSON file."""
    try:
        with open(args.from_json, "r") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error reading JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    devices = [
        Device(
            type=d["type"], model=d["model"], name=d["name"],
            x=d.get("x", 0), y=d.get("y", 0), config=d.get("config", {}),
        )
        for d in data.get("devices", [])
    ]
    links = [
        Link(
            from_device=lk["from_device"], from_port=lk["from_port"],
            to_device=lk["to_device"], to_port=lk["to_port"],
        )
        for lk in data.get("links", [])
    ]

    layout_type = data.get("layout")
    if layout_type:
        names = [d.name for d in devices]
        try:
            positions = auto_layout(layout_type, names)
            for d in devices:
                d.x, d.y = positions.get(d.name, (d.x, d.y))
        except ValueError as exc:
            print(f"Layout warning: {exc}", file=sys.stderr)

    topo = Topology(
        devices=devices, links=links,
        name=data.get("name", "Imported Topology"),
        description=data.get("description"),
    )
    _write_topology(topo, args.output)


def cmd_validate(args):
    """Validate a topology JSON file."""
    try:
        with open(args.validate, "r") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error reading JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    devices = [
        Device(type=d["type"], model=d["model"], name=d["name"],
               x=d.get("x", 0), y=d.get("y", 0))
        for d in data.get("devices", [])
    ]
    links = [
        Link(from_device=lk["from_device"], from_port=lk["from_port"],
             to_device=lk["to_device"], to_port=lk["to_port"])
        for lk in data.get("links", [])
    ]
    topo = Topology(devices=devices, links=links)

    all_errors = []
    for d in devices:
        errs = validate_device(d)
        for e in errs:
            all_errors.append(f"Device '{d.name}': {e}")

    for lk in links:
        errs = validate_link(lk, topo)
        for e in errs:
            all_errors.append(f"Link {lk.from_device}->{lk.to_device}: {e}")

    if all_errors:
        print(f"Validation failed ({len(all_errors)} error(s)):")
        for err in all_errors:
            print(f"  ✗ {err}")
        sys.exit(1)
    else:
        print(f"✓ Topology is valid ({len(devices)} devices, {len(links)} links)")


def cmd_list_templates(args):
    """List available topology templates."""
    templates = {
        "star": "Hub-and-spoke: 1 router + 4 PCs",
        "linear": "Daisy-chain: 3 routers in a line",
        "hierarchical": "Core/distribution/access: 5 devices",
        "mesh": "Full mesh: 4 routers fully interconnected",
    }
    print("Available templates:")
    for name, desc in templates.items():
        print(f"  {name:16s} {desc}")


def cmd_list_devices(args):
    """List all devices in the catalog."""
    print("Device Catalog:")
    print(f"  {'Key':<30s} {'Category':<12s}")
    print(f"  {'-'*30} {'-'*12}")
    for key, info in sorted(DEVICE_CATALOG.items()):
        print(f"  {key:<30s} {info['category']:<12s}")


def cmd_list_ports(args):
    """List ports for a device model."""
    model = args.list_ports
    ports = get_ports(model)
    if not ports:
        print(f"No ports found for model '{model}'", file=sys.stderr)
        sys.exit(1)
    print(f"Ports for {model}:")
    for port in ports:
        print(f"  {port}")


def _write_topology(topo: Topology, output: str):
    """Serialize topology to JSON and write to file."""
    data = {
        "name": topo.name,
        "description": topo.description,
        "devices": [
            {"type": d.type, "model": d.model, "name": d.name,
             "x": round(d.x, 1), "y": round(d.y, 1), "config": d.config}
            for d in topo.devices
        ],
        "links": [
            {"from_device": lk.from_device, "from_port": lk.from_port,
             "to_device": lk.to_device, "to_port": lk.to_port}
            for lk in topo.links
        ],
    }
    with open(output, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Topology written to {output} ({len(topo.devices)} devices, {len(topo.links)} links)")


def main():
    parser = argparse.ArgumentParser(
        description="Cisco Packet Tracer topology generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--template", choices=["star", "linear", "hierarchical", "mesh"],
                        help="Generate topology from a built-in template")
    parser.add_argument("--output", default="topology.pkt",
                        help="Output file path (default: topology.pkt)")
    parser.add_argument("--from-json", metavar="FILE",
                        help="Load topology from a JSON file")
    parser.add_argument("--list-templates", action="store_true",
                        help="List available topology templates")
    parser.add_argument("--list-devices", action="store_true",
                        help="List all devices in the catalog")
    parser.add_argument("--list-ports", metavar="MODEL",
                        help="List ports for a device model")
    parser.add_argument("--validate", metavar="FILE",
                        help="Validate a topology JSON file")

    args = parser.parse_args()

    if args.list_templates:
        cmd_list_templates(args)
    elif args.list_devices:
        cmd_list_devices(args)
    elif args.list_ports:
        cmd_list_ports(args)
    elif args.validate:
        cmd_validate(args)
    elif args.from_json:
        cmd_from_json(args)
    elif args.template:
        cmd_template(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
