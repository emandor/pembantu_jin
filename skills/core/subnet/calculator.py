"""IP subnetting and VLSM calculator using Python's stdlib ipaddress module."""

from __future__ import annotations

import ipaddress
import math
from dataclasses import dataclass


@dataclass
class SubnetInfo:
    """Complete information about an IP subnet."""

    network: str
    broadcast: str
    first_host: str
    last_host: str
    netmask: str
    wildcard: str
    prefix_length: int
    total_hosts: int
    usable_hosts: int


def subnet_info(network: str) -> SubnetInfo:
    """Return all subnet details for a CIDR notation network.

    Args:
        network: Network in CIDR notation (e.g., "192.168.1.0/24").

    Returns:
        SubnetInfo with all computed subnet fields.
    """
    net = ipaddress.ip_network(network, strict=False)
    total = net.num_addresses
    netmask = net.netmask
    wildcard = net.hostmask

    if net.prefixlen == 32:
        first_host = last_host = str(net.network_address)
        broadcast = str(net.network_address)
        usable = 1
    elif net.prefixlen == 31:
        # Point-to-point link — both addresses are usable, no broadcast
        first_host = str(net.network_address)
        last_host = str(net.broadcast_address)
        broadcast = str(net.broadcast_address)
        usable = 2
    else:
        first_host = str(net.network_address + 1)
        last_host = str(net.broadcast_address - 1)
        broadcast = str(net.broadcast_address)
        usable = max(total - 2, 0)

    return SubnetInfo(
        network=str(net.network_address) + "/" + str(net.prefixlen),
        broadcast=broadcast,
        first_host=first_host,
        last_host=last_host,
        netmask=str(netmask),
        wildcard=str(wildcard),
        prefix_length=net.prefixlen,
        total_hosts=total,
        usable_hosts=usable,
    )


def split_subnet(network: str, new_prefix: int) -> list[SubnetInfo]:
    """Split a network into smaller subnets with the given prefix length.

    Args:
        network: Parent network in CIDR notation (e.g., "192.168.1.0/24").
        new_prefix: Prefix length for the smaller subnets (must be larger
            than the parent prefix).

    Returns:
        List of SubnetInfo for each resulting subnet.

    Raises:
        ValueError: If new_prefix is not larger than the parent prefix.
    """
    net = ipaddress.ip_network(network, strict=False)
    if new_prefix <= net.prefixlen:
        raise ValueError(
            f"new_prefix ({new_prefix}) must be larger than the "
            f"parent prefix ({net.prefixlen})"
        )
    return [subnet_info(str(sub)) for sub in net.subnets(new_prefix=new_prefix)]


def vlsm_allocate(network: str, host_requirements: list[int]) -> list[SubnetInfo]:
    """Allocate subnets using Variable Length Subnet Masking (VLSM).

    Subnets are allocated largest-first to minimise wasted address space.

    Args:
        network: Parent network in CIDR notation (e.g., "10.0.0.0/16").
        host_requirements: List of required usable-host counts per subnet
            (e.g., [50, 30, 10]).

    Returns:
        List of SubnetInfo in the order subnets are allocated (largest first).

    Raises:
        ValueError: If the parent network cannot accommodate all requirements.
    """
    net = ipaddress.ip_network(network, strict=False)
    sorted_reqs = sorted(host_requirements, reverse=True)

    allocated: list[SubnetInfo] = []
    next_addr = net.network_address

    for req in sorted_reqs:
        # Need req usable hosts → total addresses = req + 2 (network + broadcast)
        # but at least 4 (i.e. /30 minimum for a usable subnet)
        needed = req + 2
        prefix = 32 - max(math.ceil(math.log2(needed)), 2)

        candidate = ipaddress.ip_network(f"{next_addr}/{prefix}", strict=False)

        # Align: if network address drifted, snap forward to the next boundary
        if candidate.network_address < next_addr:
            # Move to the next aligned block
            offset = int(next_addr) - int(candidate.network_address)
            blocks_skip = math.ceil(offset / candidate.num_addresses)
            aligned_start = int(candidate.network_address) + blocks_skip * candidate.num_addresses
            candidate = ipaddress.ip_network(
                f"{ipaddress.ip_address(aligned_start)}/{prefix}", strict=False
            )

        if int(candidate.broadcast_address) > int(net.broadcast_address):
            raise ValueError(
                f"Network {network} is too small to accommodate all host "
                f"requirements (failed at {req} hosts)"
            )

        allocated.append(subnet_info(str(candidate)))
        next_addr = candidate.broadcast_address + 1

    return allocated


def supernet(networks: list[str]) -> str:
    """Find the smallest supernet that contains all given networks.

    Args:
        networks: List of networks in CIDR notation.

    Returns:
        The smallest covering supernet in CIDR notation.

    Raises:
        ValueError: If the network list is empty.
    """
    if not networks:
        raise ValueError("networks list must not be empty")

    nets = [ipaddress.ip_network(n, strict=False) for n in networks]
    min_addr = min(int(n.network_address) for n in nets)
    max_addr = max(int(n.broadcast_address) for n in nets)

    version = nets[0].version
    addr_cls = ipaddress.IPv4Address if version == 4 else ipaddress.IPv6Address
    max_bits = 32 if version == 4 else 128

    for prefix in range(max_bits, -1, -1):
        candidate = ipaddress.ip_network(
            f"{addr_cls(min_addr)}/{prefix}", strict=False
        )
        if (
            int(candidate.network_address) <= min_addr
            and int(candidate.broadcast_address) >= max_addr
        ):
            return str(candidate)

    # Fallback (should never be reached for valid input)
    return str(
        ipaddress.ip_network(f"{addr_cls(min_addr)}/0", strict=False)
    )


def is_overlap(net1: str, net2: str) -> bool:
    """Check whether two networks overlap.

    Args:
        net1: First network in CIDR notation.
        net2: Second network in CIDR notation.

    Returns:
        True if the networks share any addresses.
    """
    a = ipaddress.ip_network(net1, strict=False)
    b = ipaddress.ip_network(net2, strict=False)
    return a.overlaps(b)


def summarize_routes(networks: list[str]) -> list[str]:
    """Summarize a list of networks into the minimum set of routes.

    Args:
        networks: List of networks in CIDR notation.

    Returns:
        Collapsed list of network strings.
    """
    nets = [ipaddress.ip_network(n, strict=False) for n in networks]
    collapsed = ipaddress.collapse_addresses(nets)
    return [str(n) for n in collapsed]
