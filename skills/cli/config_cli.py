#!/usr/bin/env python3
"""CLI for Cisco IOS configuration generation."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config.models import (
    DeviceConfig, InterfaceConfig, OspfConfig,
)
from core.config.ios_generator import (
    generate_config, generate_interface_config, generate_ospf_config,
)


def cmd_generate(args):
    """Generate a full device configuration."""
    config = DeviceConfig(
        hostname=args.hostname,
        device_type=args.type,
    )

    if args.enable_secret:
        config.enable_secret = args.enable_secret
    if args.domain:
        config.domain_name = args.domain
    if args.banner:
        config.banner_motd = args.banner

    print(generate_config(config))


def cmd_interface(args):
    """Generate an interface configuration block."""
    iface = InterfaceConfig(
        name=args.name,
        ip_address=args.ip,
        subnet_mask=args.mask,
        shutdown=args.shutdown,
    )

    if args.description:
        iface.description = args.description
    if args.switchport:
        iface.switchport_mode = args.switchport
    if args.vlan is not None:
        iface.vlan = args.vlan
    if args.speed:
        iface.speed = args.speed
    if args.duplex:
        iface.duplex = args.duplex

    print(generate_interface_config(iface))


def cmd_ospf(args):
    """Generate an OSPF configuration block."""
    ospf = OspfConfig(process_id=args.process_id)

    if args.router_id:
        ospf.router_id = args.router_id

    if args.network:
        for entry in args.network:
            parts = entry.split(",")
            if len(parts) != 3:
                print(f"Error: --network expects 'NETWORK,WILDCARD,AREA', got '{entry}'",
                      file=sys.stderr)
                sys.exit(1)
            try:
                ospf.networks.append((parts[0], parts[1], int(parts[2])))
            except ValueError:
                print(f"Error: area must be integer in '{entry}'", file=sys.stderr)
                sys.exit(1)

    print(generate_ospf_config(ospf))


def main():
    parser = argparse.ArgumentParser(
        description="Cisco IOS configuration generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # generate
    p_gen = subparsers.add_parser("generate", help="Generate a full device configuration")
    p_gen.add_argument("--hostname", required=True, help="Device hostname")
    p_gen.add_argument("--type", required=True, choices=["router", "switch"],
                       help="Device type")
    p_gen.add_argument("--enable-secret", help="Enable secret password")
    p_gen.add_argument("--domain", help="Domain name")
    p_gen.add_argument("--banner", help="MOTD banner text")

    # interface
    p_iface = subparsers.add_parser("interface", help="Generate an interface config block")
    p_iface.add_argument("--name", required=True, help="Interface name (e.g. GigabitEthernet0/0)")
    p_iface.add_argument("--ip", help="IP address")
    p_iface.add_argument("--mask", help="Subnet mask")
    p_iface.add_argument("--description", help="Interface description")
    p_iface.add_argument("--shutdown", action="store_true", default=False,
                         help="Leave interface in shutdown state (default: no shutdown)")
    p_iface.add_argument("--switchport", choices=["access", "trunk"],
                         help="Switchport mode")
    p_iface.add_argument("--vlan", type=int, help="Access VLAN ID")
    p_iface.add_argument("--speed", help="Interface speed")
    p_iface.add_argument("--duplex", help="Interface duplex")

    # ospf
    p_ospf = subparsers.add_parser("ospf", help="Generate an OSPF config block")
    p_ospf.add_argument("--process-id", required=True, type=int, help="OSPF process ID")
    p_ospf.add_argument("--router-id", help="OSPF router ID")
    p_ospf.add_argument("--network", action="append", metavar="NET,WILDCARD,AREA",
                        help="Network statement (repeatable, e.g. '192.168.1.0,0.0.0.255,0')")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    commands = {
        "generate": cmd_generate,
        "interface": cmd_interface,
        "ospf": cmd_ospf,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
