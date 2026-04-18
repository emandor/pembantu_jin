"""Helper functions to generate diagnostic command sequences."""

from __future__ import annotations


def connectivity_diagnostic(source: str, destination: str) -> list[str]:
    """Return an ordered list of IOS commands to diagnose connectivity."""
    return [
        f"ping {destination}",
        f"ping {destination} source {source}",
        f"traceroute {destination} source {source}",
        f"show ip route {destination}",
        f"show ip arp | include {destination}",
        "show ip interface brief",
        "show interfaces status",
        "show ip access-lists",
        f"show ip nat translations | include {destination}",
        "show logging | include err|down",
    ]


def interface_diagnostic(interface: str) -> list[str]:
    """Return commands to diagnose a specific interface."""
    return [
        f"show interfaces {interface}",
        f"show interfaces {interface} status",
        f"show interfaces {interface} switchport",
        f"show interfaces {interface} counters",
        f"show interfaces {interface} counters errors",
        f"show spanning-tree interface {interface}",
        f"show ip interface {interface}",
        f"show run interface {interface}",
        f"show cdp neighbors {interface} detail",
        f"show logging | include {interface}",
    ]


def routing_diagnostic(protocol: str = "all") -> list[str]:
    """Return commands to diagnose routing for the given protocol.

    Args:
        protocol: One of 'ospf', 'eigrp', 'bgp', 'static', or 'all'.
    """
    common = [
        "show ip route",
        "show ip route summary",
        "show ip protocols",
    ]

    protocol_cmds: dict[str, list[str]] = {
        "ospf": [
            "show ip ospf neighbor",
            "show ip ospf interface brief",
            "show ip ospf database",
            "show ip route ospf",
            "show run | section router ospf",
        ],
        "eigrp": [
            "show ip eigrp neighbors",
            "show ip eigrp topology",
            "show ip route eigrp",
            "show run | section router eigrp",
        ],
        "bgp": [
            "show ip bgp summary",
            "show ip bgp neighbors",
            "show ip bgp",
            "show ip route bgp",
            "show run | section router bgp",
        ],
        "static": [
            "show ip route static",
            "show run | include ip route",
        ],
    }

    proto = protocol.lower()
    if proto == "all":
        extra: list[str] = []
        for cmds in protocol_cmds.values():
            extra.extend(cmds)
        return common + extra

    if proto in protocol_cmds:
        return common + protocol_cmds[proto]

    return common
