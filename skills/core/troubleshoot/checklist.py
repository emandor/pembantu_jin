"""Layer-by-layer troubleshooting decision trees."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CheckItem:
    layer: int
    category: str
    check: str
    command: str
    expected: str
    fix: str


LAYER_NAMES = {
    1: "Physical",
    2: "Data Link",
    3: "Network",
    4: "Transport/App",
}

TROUBLESHOOTING_CHECKLIST: list[CheckItem] = [
    # --- Layer 1 (Physical) ---
    CheckItem(
        layer=1,
        category="cable",
        check="Cable connected to correct port",
        command="show interfaces status",
        expected="Interface shows 'connected'",
        fix="Reseat or replace the cable; verify correct port assignment.",
    ),
    CheckItem(
        layer=1,
        category="interface",
        check="Interface is administratively up",
        command="show interfaces <intf>",
        expected="Line protocol is up",
        fix="Enter interface config and run 'no shutdown'.",
    ),
    CheckItem(
        layer=1,
        category="speed_duplex",
        check="Speed and duplex negotiated correctly",
        command="show interfaces <intf>",
        expected="Full-duplex, speed matches remote end",
        fix="Hard-set speed and duplex on both ends: 'speed 1000' / 'duplex full'.",
    ),
    # --- Layer 2 (Data Link) ---
    CheckItem(
        layer=2,
        category="mac",
        check="MAC address learned on correct port",
        command="show mac address-table",
        expected="MAC appears on expected interface",
        fix="Check cable, VLAN assignment, and port security settings.",
    ),
    CheckItem(
        layer=2,
        category="vlan",
        check="Port assigned to correct VLAN",
        command="show vlan brief",
        expected="Interface listed under correct VLAN",
        fix="Reassign port: 'switchport access vlan <id>'.",
    ),
    CheckItem(
        layer=2,
        category="stp",
        check="STP port state is forwarding",
        command="show spanning-tree interface <intf>",
        expected="Port role is Designated/Root, state is FWD",
        fix="Check for loops; adjust STP priority or use portfast for access ports.",
    ),
    CheckItem(
        layer=2,
        category="trunk",
        check="Trunk link passing required VLANs",
        command="show interfaces trunk",
        expected="Required VLANs in allowed and active lists",
        fix="Add VLANs to trunk: 'switchport trunk allowed vlan add <id>'.",
    ),
    CheckItem(
        layer=2,
        category="trunk",
        check="Trunk encapsulation and mode match",
        command="show interfaces <intf> switchport",
        expected="Mode: trunk, Encapsulation matches peer (802.1Q)",
        fix="Set trunk mode: 'switchport mode trunk' and encapsulation if needed.",
    ),
    # --- Layer 3 (Network) ---
    CheckItem(
        layer=3,
        category="ip_config",
        check="IP address and subnet mask are correct",
        command="show ip interface brief",
        expected="Correct IP, status up/up",
        fix="Reconfigure IP: 'ip address <ip> <mask>'.",
    ),
    CheckItem(
        layer=3,
        category="routing",
        check="Route to destination exists in routing table",
        command="show ip route <destination>",
        expected="Route present with correct next-hop",
        fix="Add static route or verify dynamic routing protocol config.",
    ),
    CheckItem(
        layer=3,
        category="routing",
        check="Default route is configured",
        command="show ip route 0.0.0.0",
        expected="Gateway of last resort is set",
        fix="Add default route: 'ip route 0.0.0.0 0.0.0.0 <next-hop>'.",
    ),
    CheckItem(
        layer=3,
        category="ospf",
        check="OSPF neighbor adjacency formed",
        command="show ip ospf neighbor",
        expected="Neighbor in FULL state",
        fix="Verify area ID, hello/dead timers, authentication, and network type match.",
    ),
    CheckItem(
        layer=3,
        category="eigrp",
        check="EIGRP neighbor adjacency formed",
        command="show ip eigrp neighbors",
        expected="Neighbor listed with correct AS number",
        fix="Verify AS number, K-values, and network statements match.",
    ),
    CheckItem(
        layer=3,
        category="acl",
        check="ACLs not blocking traffic",
        command="show ip access-lists",
        expected="No deny entries matching desired traffic (or permit exists)",
        fix="Modify ACL to permit required traffic; check ACL application direction.",
    ),
    # --- Layer 4+ (Transport/App) ---
    CheckItem(
        layer=4,
        category="nat",
        check="NAT translations are occurring",
        command="show ip nat translations",
        expected="Translation entries present for expected flows",
        fix="Verify NAT inside/outside interfaces and ACL/pool configuration.",
    ),
    CheckItem(
        layer=4,
        category="nat",
        check="Port forwarding configured correctly",
        command="show run | section ip nat",
        expected="Static NAT entry maps external port to internal host:port",
        fix="Add/correct static NAT: 'ip nat inside source static tcp <in-ip> <port> <out-ip> <port>'.",
    ),
    CheckItem(
        layer=4,
        category="dns",
        check="DNS resolution is working",
        command="nslookup <hostname>",
        expected="Returns correct IP address",
        fix="Verify DNS server config: 'ip name-server <dns-ip>'; check reachability to DNS server.",
    ),
]


def get_checklist(
    layer: int | None = None,
    category: str | None = None,
) -> list[CheckItem]:
    """Filter the troubleshooting checklist by layer and/or category."""
    items = TROUBLESHOOTING_CHECKLIST
    if layer is not None:
        items = [i for i in items if i.layer == layer]
    if category is not None:
        cat_lower = category.lower()
        items = [i for i in items if i.category.lower() == cat_lower]
    return items


def format_checklist(items: list[CheckItem]) -> str:
    """Pretty-print checklist items as numbered steps grouped by layer."""
    if not items:
        return "No checklist items found."

    grouped: dict[int, list[CheckItem]] = {}
    for item in items:
        grouped.setdefault(item.layer, []).append(item)

    lines: list[str] = []
    for layer in sorted(grouped):
        layer_name = LAYER_NAMES.get(layer, f"Layer {layer}")
        lines.append(f"=== Layer {layer} ({layer_name}) ===")
        for idx, item in enumerate(grouped[layer], start=1):
            lines.append(f"  {idx}. [{item.category.upper()}] {item.check}")
            lines.append(f"     Command : {item.command}")
            lines.append(f"     Expected: {item.expected}")
            lines.append(f"     Fix     : {item.fix}")
        lines.append("")

    return "\n".join(lines)
