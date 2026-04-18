"""Common network issue pattern matching."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class IssuePattern:
    name: str
    symptoms: list[str] = field(default_factory=list)
    probable_causes: list[str] = field(default_factory=list)
    diagnostic_commands: list[str] = field(default_factory=list)
    resolution_steps: list[str] = field(default_factory=list)


COMMON_ISSUES: list[IssuePattern] = [
    IssuePattern(
        name="No connectivity",
        symptoms=[
            "ping fails",
            "host unreachable",
            "no response",
            "request timed out",
            "destination unreachable",
        ],
        probable_causes=[
            "Cable disconnected or faulty",
            "Interface administratively down",
            "Wrong VLAN assignment",
            "IP address misconfiguration",
            "Missing route to destination",
        ],
        diagnostic_commands=[
            "show interfaces status",
            "show interfaces <intf>",
            "show vlan brief",
            "show ip interface brief",
            "show ip route",
            "ping <destination>",
        ],
        resolution_steps=[
            "Verify physical connectivity and cable integrity",
            "Ensure interface is no shutdown",
            "Confirm correct VLAN assignment on access port",
            "Verify IP address and subnet mask",
            "Add missing route or fix default gateway",
        ],
    ),
    IssuePattern(
        name="Intermittent connectivity",
        symptoms=[
            "packet loss",
            "intermittent",
            "drops",
            "flapping",
            "unstable",
            "sporadic",
        ],
        probable_causes=[
            "Duplex mismatch causing late collisions",
            "STP topology reconvergence",
            "Overloaded or congested link",
            "Flapping interface (bad cable/SFP)",
            "Broadcast storm",
        ],
        diagnostic_commands=[
            "show interfaces <intf>",
            "show interfaces counters errors",
            "show spanning-tree detail",
            "show processes cpu",
            "show logging",
        ],
        resolution_steps=[
            "Hard-set speed and duplex on both ends",
            "Enable portfast on access ports; check for loops",
            "Identify and resolve congestion (QoS, upgrade link)",
            "Replace faulty cable or SFP module",
            "Enable storm control on access ports",
        ],
    ),
    IssuePattern(
        name="Slow performance",
        symptoms=[
            "slow",
            "latency",
            "high delay",
            "throughput",
            "performance",
            "bandwidth",
        ],
        probable_causes=[
            "Duplex mismatch",
            "Bandwidth saturation",
            "MTU mismatch causing fragmentation",
            "QoS misconfiguration",
            "CPU overload on network device",
        ],
        diagnostic_commands=[
            "show interfaces <intf>",
            "show interfaces counters",
            "show processes cpu",
            "show policy-map interface",
            "ping <dest> size 1500 df-bit",
        ],
        resolution_steps=[
            "Verify and match speed/duplex settings",
            "Upgrade link capacity or implement QoS",
            "Ensure consistent MTU across path (check for 1500 vs 9000)",
            "Review and adjust QoS policies",
            "Investigate high CPU and remediate root cause",
        ],
    ),
    IssuePattern(
        name="Can't reach remote network",
        symptoms=[
            "remote unreachable",
            "no route to host",
            "network unreachable",
            "can't reach",
            "cannot reach",
            "remote network",
        ],
        probable_causes=[
            "Missing route to destination network",
            "Wrong or missing default gateway",
            "ACL blocking traffic",
            "Routing protocol not advertising the network",
            "Asymmetric routing causing return-path failure",
        ],
        diagnostic_commands=[
            "show ip route <network>",
            "show ip route",
            "show ip access-lists",
            "traceroute <destination>",
            "show ip protocols",
        ],
        resolution_steps=[
            "Add static route or redistribute into routing protocol",
            "Verify default gateway configuration",
            "Check and modify ACLs to permit required traffic",
            "Verify network statements in routing protocol config",
            "Check return path routing on remote devices",
        ],
    ),
    IssuePattern(
        name="OSPF neighbor not forming",
        symptoms=[
            "ospf neighbor",
            "ospf adjacency",
            "ospf down",
            "ospf stuck",
            "no ospf",
            "ospf init",
            "ospf 2-way",
        ],
        probable_causes=[
            "Area ID mismatch between neighbors",
            "Hello/dead timer mismatch",
            "Authentication mismatch or missing",
            "Network type mismatch (broadcast vs point-to-point)",
            "Subnet mask mismatch on shared link",
            "ACL blocking OSPF multicast (224.0.0.5/6)",
        ],
        diagnostic_commands=[
            "show ip ospf neighbor",
            "show ip ospf interface <intf>",
            "show ip ospf",
            "debug ip ospf adj",
            "show run | section router ospf",
        ],
        resolution_steps=[
            "Ensure area IDs match on both sides of the link",
            "Match hello and dead timers on both neighbors",
            "Configure matching authentication (type and key)",
            "Set consistent network type on both sides",
            "Verify both interfaces are in the same subnet",
            "Check ACLs are not blocking OSPF multicast traffic",
        ],
    ),
    IssuePattern(
        name="VLAN issues",
        symptoms=[
            "vlan",
            "wrong vlan",
            "vlan mismatch",
            "trunk",
            "native vlan",
            "vtp",
        ],
        probable_causes=[
            "Trunk not configured between switches",
            "VLAN not allowed on trunk",
            "Native VLAN mismatch causing CDP/STP issues",
            "VTP domain or password mismatch",
            "VLAN not created on switch (VTP transparent mode)",
        ],
        diagnostic_commands=[
            "show interfaces trunk",
            "show vlan brief",
            "show vtp status",
            "show interfaces <intf> switchport",
            "show spanning-tree vlan <id>",
        ],
        resolution_steps=[
            "Configure trunk: 'switchport mode trunk'",
            "Allow VLAN on trunk: 'switchport trunk allowed vlan add <id>'",
            "Match native VLAN on both ends of the trunk",
            "Verify VTP domain, password, and mode",
            "Manually create VLAN if in VTP transparent mode",
        ],
    ),
    IssuePattern(
        name="DHCP not working",
        symptoms=[
            "dhcp",
            "no ip address",
            "apipa",
            "169.254",
            "dhcp timeout",
            "dhcp discover",
        ],
        probable_causes=[
            "DHCP helper address missing on gateway interface",
            "DHCP pool exhausted (no available leases)",
            "DHCP scope/network statement wrong",
            "DHCP server unreachable",
            "Port security blocking DHCP frames",
        ],
        diagnostic_commands=[
            "show ip dhcp binding",
            "show ip dhcp pool",
            "show ip dhcp server statistics",
            "show run | section dhcp",
            "show ip helper-address",
            "debug ip dhcp server events",
        ],
        resolution_steps=[
            "Add 'ip helper-address <dhcp-server>' on client gateway",
            "Expand DHCP pool or reduce lease time",
            "Correct the DHCP pool network/mask to match the client subnet",
            "Verify routing between client VLAN and DHCP server",
            "Check port security is not blocking DHCP traffic",
        ],
    ),
    IssuePattern(
        name="DNS not resolving",
        symptoms=[
            "dns",
            "name resolution",
            "nslookup",
            "can't resolve",
            "cannot resolve",
            "unknown host",
        ],
        probable_causes=[
            "DNS server unreachable from the host",
            "Wrong DNS server address configured",
            "DNS server not responding (service down)",
            "Firewall/ACL blocking DNS (UDP/TCP 53)",
            "Domain name misconfigured",
        ],
        diagnostic_commands=[
            "nslookup <hostname>",
            "show run | include name-server",
            "ping <dns-server-ip>",
            "show ip access-lists",
            "show hosts",
        ],
        resolution_steps=[
            "Verify DNS server IP: 'ip name-server <ip>'",
            "Test reachability to DNS server with ping",
            "Check firewall/ACL rules allow UDP/TCP 53",
            "Restart DNS service or use alternate DNS server",
            "Verify domain lookup is enabled: 'ip domain-lookup'",
        ],
    ),
]


def match_symptoms(symptoms: list[str]) -> list[IssuePattern]:
    """Return patterns whose symptoms match any of the user-described keywords.

    Uses simple case-insensitive keyword matching: a pattern matches if any
    user-supplied symptom appears as a substring in any of the pattern's
    symptom strings, or vice versa.
    """
    if not symptoms:
        return []

    user_keywords = [s.lower() for s in symptoms]
    matched: list[IssuePattern] = []

    for pattern in COMMON_ISSUES:
        pattern_keywords = [s.lower() for s in pattern.symptoms]
        if _keywords_overlap(user_keywords, pattern_keywords):
            matched.append(pattern)

    return matched


def _keywords_overlap(user: list[str], pattern: list[str]) -> bool:
    """Check if any user keyword is a substring of a pattern keyword or vice versa."""
    for u in user:
        for p in pattern:
            if u in p or p in u:
                return True
    return False


def format_diagnosis(pattern: IssuePattern) -> str:
    """Pretty-print a diagnosis for a matched issue pattern."""
    lines: list[str] = []
    lines.append(f"=== Diagnosis: {pattern.name} ===")

    lines.append("\nSymptoms:")
    for s in pattern.symptoms:
        lines.append(f"  - {s}")

    lines.append("\nProbable Causes:")
    for idx, cause in enumerate(pattern.probable_causes, start=1):
        lines.append(f"  {idx}. {cause}")

    lines.append("\nDiagnostic Commands:")
    for cmd in pattern.diagnostic_commands:
        lines.append(f"  # {cmd}")

    lines.append("\nResolution Steps:")
    for idx, step in enumerate(pattern.resolution_steps, start=1):
        lines.append(f"  {idx}. {step}")

    return "\n".join(lines)
