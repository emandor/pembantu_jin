"""Cisco IOS CLI configuration generator.

Builds valid IOS CLI command blocks from data models using pure Python
string construction (no Jinja2 dependency required).
"""

from __future__ import annotations

from .models import (
    AclConfig,
    DeviceConfig,
    EigrpConfig,
    InterfaceConfig,
    OspfConfig,
    VlanConfig,
)


def generate_interface_config(iface: InterfaceConfig) -> str:
    """Generate the CLI block for a single interface."""
    lines: list[str] = []
    lines.append(f"interface {iface.name}")

    if iface.description:
        lines.append(f" description {iface.description}")

    # Layer-3 addressing
    if iface.ip_address and iface.subnet_mask:
        lines.append(f" ip address {iface.ip_address} {iface.subnet_mask}")

    # Switchport settings
    if iface.switchport_mode:
        lines.append(f" switchport mode {iface.switchport_mode}")
        if iface.switchport_mode == "access" and iface.vlan is not None:
            lines.append(f" switchport access vlan {iface.vlan}")
        if iface.switchport_mode == "trunk":
            if iface.native_vlan is not None:
                lines.append(f" switchport trunk native vlan {iface.native_vlan}")
            if iface.allowed_vlans:
                vlan_str = ",".join(str(v) for v in iface.allowed_vlans)
                lines.append(f" switchport trunk allowed vlan {vlan_str}")

    # Physical settings
    if iface.speed:
        lines.append(f" speed {iface.speed}")
    if iface.duplex:
        lines.append(f" duplex {iface.duplex}")

    if iface.shutdown:
        lines.append(" shutdown")
    else:
        lines.append(" no shutdown")

    lines.append("!")
    return "\n".join(lines)


def generate_vlan_config(vlans: list[VlanConfig]) -> str:
    """Generate VLAN database configuration blocks."""
    if not vlans:
        return ""

    lines: list[str] = []
    for vlan in vlans:
        lines.append(f"vlan {vlan.vlan_id}")
        lines.append(f" name {vlan.name}")
        if vlan.description:
            lines.append(f" description {vlan.description}")
        lines.append("!")
    return "\n".join(lines)


def generate_ospf_config(ospf: OspfConfig) -> str:
    """Generate OSPF routing configuration block."""
    lines: list[str] = []
    lines.append(f"router ospf {ospf.process_id}")

    if ospf.router_id:
        lines.append(f" router-id {ospf.router_id}")

    for network, wildcard, area in ospf.networks:
        lines.append(f" network {network} {wildcard} area {area}")

    lines.append("!")
    return "\n".join(lines)


def generate_eigrp_config(eigrp: EigrpConfig) -> str:
    """Generate EIGRP routing configuration block."""
    lines: list[str] = []
    lines.append(f"router eigrp {eigrp.as_number}")

    for network in eigrp.networks:
        lines.append(f" network {network}")

    if not eigrp.auto_summary:
        lines.append(" no auto-summary")

    lines.append("!")
    return "\n".join(lines)


def generate_acl_config(acl: AclConfig) -> str:
    """Generate an access-control list configuration block."""
    lines: list[str] = []

    if acl.acl_type == "standard":
        for entry in acl.entries:
            parts = [f"access-list {acl.number_or_name}", entry.action, entry.source]
            if entry.source_wildcard:
                parts.append(entry.source_wildcard)
            lines.append(" ".join(parts))
    else:
        # Extended — named or numbered
        is_named = isinstance(acl.number_or_name, str) and not acl.number_or_name.isdigit()
        if is_named:
            lines.append(f"ip access-list extended {acl.number_or_name}")
            for entry in acl.entries:
                lines.append(f" {_format_extended_entry(entry)}")
        else:
            for entry in acl.entries:
                lines.append(
                    f"access-list {acl.number_or_name} "
                    f"{_format_extended_entry(entry)}"
                )

    lines.append("!")
    return "\n".join(lines)


def _format_extended_entry(entry: "AclEntry") -> str:  # noqa: F821
    """Format a single extended ACL entry."""
    from .models import AclEntry as _AclEntry  # noqa: F811 — deferred to avoid cycle

    parts = [entry.action, entry.protocol, entry.source]
    if entry.source_wildcard:
        parts.append(entry.source_wildcard)
    if entry.destination:
        parts.append(entry.destination)
        if entry.dest_wildcard:
            parts.append(entry.dest_wildcard)
    if entry.port:
        parts.append(f"eq {entry.port}")
    return " ".join(parts)


def _generate_static_routes(config: DeviceConfig) -> str:
    """Generate static route commands."""
    lines: list[str] = []
    for route in config.static_routes:
        parts = [f"ip route {route.destination} {route.mask}"]
        if route.next_hop:
            parts.append(route.next_hop)
        if route.exit_interface:
            parts.append(route.exit_interface)
        if route.admin_distance is not None:
            parts.append(str(route.admin_distance))
        lines.append(" ".join(parts))
    if lines:
        lines.append("!")
    return "\n".join(lines)


def generate_config(config: DeviceConfig) -> str:
    """Generate a full IOS running-configuration from a DeviceConfig."""
    sections: list[str] = []

    # Header
    sections.append("!\n! Generated IOS Configuration\n!")

    # Global settings
    sections.append(f"hostname {config.hostname}")
    sections.append("!")

    if config.enable_secret:
        sections.append(f"enable secret {config.enable_secret}")
        sections.append("!")

    if config.domain_name:
        sections.append(f"ip domain-name {config.domain_name}")

    for dns in config.dns_servers:
        sections.append(f"ip name-server {dns}")

    if config.domain_name or config.dns_servers:
        sections.append("!")

    if config.banner_motd:
        sections.append(f"banner motd #{config.banner_motd}#")
        sections.append("!")

    # VLANs (switches)
    if config.vlans:
        sections.append(generate_vlan_config(config.vlans))

    # Interfaces
    for iface in config.interfaces:
        sections.append(generate_interface_config(iface))

    # Routing
    if config.ospf:
        sections.append(generate_ospf_config(config.ospf))

    if config.eigrp:
        sections.append(generate_eigrp_config(config.eigrp))

    # Static routes
    if config.static_routes:
        sections.append(_generate_static_routes(config))

    # ACLs
    for acl in config.acls:
        sections.append(generate_acl_config(acl))

    # Footer
    sections.append("!\nend")

    return "\n".join(sections)
