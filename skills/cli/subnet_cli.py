#!/usr/bin/env python3
"""CLI for IP subnet calculations."""

import argparse
import os
import sys
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.subnet.calculator import (
    subnet_info, split_subnet, vlsm_allocate, summarize_routes,
)
from core.subnet.visualizer import subnet_table, vlsm_table


def cmd_info(args):
    """Display full subnet information for a CIDR block."""
    try:
        info = subnet_info(args.cidr)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Network:       {info.network}")
    print(f"Netmask:       {info.netmask}")
    print(f"Wildcard:      {info.wildcard}")
    print(f"Broadcast:     {info.broadcast}")
    print(f"First host:    {info.first_host}")
    print(f"Last host:     {info.last_host}")
    print(f"Prefix length: /{info.prefix_length}")
    print(f"Total addrs:   {info.total_hosts}")
    print(f"Usable hosts:  {info.usable_hosts}")


def cmd_split(args):
    """Split a network into equal subnets."""
    try:
        subnets = split_subnet(args.cidr, args.prefix)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Splitting {args.cidr} into /{args.prefix} subnets ({len(subnets)} subnets):\n")
    print(subnet_table(subnets))


def cmd_vlsm(args):
    """Allocate subnets using VLSM."""
    hosts = args.hosts
    try:
        results = vlsm_allocate(args.cidr, hosts)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    descriptions = [f"Subnet {i+1} ({h} hosts)" for i, h in enumerate(
        sorted(hosts, reverse=True)
    )]
    print(f"VLSM allocation from {args.cidr}:\n")
    print(subnet_table(results, descriptions))


def cmd_summarize(args):
    """Summarize multiple networks into minimal routes."""
    try:
        routes = summarize_routes(args.cidrs)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Input networks:  {len(args.cidrs)}")
    print(f"Summary routes:  {len(routes)}")
    print()
    for route in routes:
        print(f"  {route}")


def main():
    parser = argparse.ArgumentParser(
        description="IP subnet calculator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # info
    p_info = subparsers.add_parser("info", help="Show subnet information for a CIDR block")
    p_info.add_argument("cidr", help="Network in CIDR notation (e.g. 192.168.1.0/24)")

    # split
    p_split = subparsers.add_parser("split", help="Split a network into equal subnets")
    p_split.add_argument("cidr", help="Parent network in CIDR notation")
    p_split.add_argument("prefix", type=int, help="New prefix length for subnets")

    # vlsm
    p_vlsm = subparsers.add_parser("vlsm", help="VLSM allocation by host requirements")
    p_vlsm.add_argument("cidr", help="Parent network in CIDR notation")
    p_vlsm.add_argument("hosts", type=int, nargs="+", help="Required host counts per subnet")

    # summarize
    p_summarize = subparsers.add_parser("summarize", help="Summarize networks into minimal routes")
    p_summarize.add_argument("cidrs", nargs="+", help="Networks in CIDR notation")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    commands = {
        "info": cmd_info,
        "split": cmd_split,
        "vlsm": cmd_vlsm,
        "summarize": cmd_summarize,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
