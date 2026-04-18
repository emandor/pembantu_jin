"""Data models for Cisco IOS configuration parameters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class InterfaceConfig:
    """Configuration for a network interface."""

    name: str
    ip_address: str | None = None
    subnet_mask: str | None = None
    description: str | None = None
    shutdown: bool = True
    speed: str | None = None
    duplex: str | None = None
    switchport_mode: str | None = None  # "access" or "trunk"
    vlan: int | None = None
    native_vlan: int | None = None
    allowed_vlans: list[int] | None = None


@dataclass
class VlanConfig:
    """Configuration for a VLAN."""

    vlan_id: int
    name: str
    description: str | None = None


@dataclass
class OspfConfig:
    """OSPF routing configuration."""

    process_id: int
    router_id: str | None = None
    networks: list[tuple[str, str, int]] = field(default_factory=list)
    """Each entry is (network, wildcard_mask, area)."""


@dataclass
class EigrpConfig:
    """EIGRP routing configuration."""

    as_number: int
    networks: list[str] = field(default_factory=list)
    auto_summary: bool = False


@dataclass
class AclEntry:
    """A single ACL rule entry."""

    action: str  # "permit" or "deny"
    protocol: str
    source: str
    source_wildcard: str | None = None
    destination: str | None = None
    dest_wildcard: str | None = None
    port: str | None = None


@dataclass
class AclConfig:
    """Access control list configuration."""

    number_or_name: str | int
    entries: list[AclEntry] = field(default_factory=list)
    acl_type: str = "extended"  # "standard" or "extended"


@dataclass
class StaticRoute:
    """Static route entry."""

    destination: str
    mask: str
    next_hop: str | None = None
    exit_interface: str | None = None
    admin_distance: int | None = None


@dataclass
class DeviceConfig:
    """Top-level device configuration aggregating all sub-configs."""

    hostname: str
    device_type: str = "router"  # "router" or "switch"
    enable_secret: str | None = None
    interfaces: list[InterfaceConfig] = field(default_factory=list)
    vlans: list[VlanConfig] = field(default_factory=list)
    ospf: OspfConfig | None = None
    eigrp: EigrpConfig | None = None
    acls: list[AclConfig] = field(default_factory=list)
    static_routes: list[StaticRoute] = field(default_factory=list)
    banner_motd: str | None = None
    domain_name: str | None = None
    dns_servers: list[str] = field(default_factory=list)
