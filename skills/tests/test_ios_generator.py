"""Tests for core.config.ios_generator — IOS CLI configuration generation."""

import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

import pytest
from core.config.models import (
    InterfaceConfig, VlanConfig, OspfConfig, EigrpConfig,
    AclEntry, AclConfig, DeviceConfig, StaticRoute,
)
from core.config.ios_generator import (
    generate_interface_config, generate_vlan_config,
    generate_ospf_config, generate_eigrp_config,
    generate_acl_config, generate_config,
)


# ---------------------------------------------------------------------------
# generate_interface_config
# ---------------------------------------------------------------------------

class TestGenerateInterfaceConfig:
    def test_router_port_with_ip(self):
        iface = InterfaceConfig(
            name="GigabitEthernet0/0",
            ip_address="192.168.1.1",
            subnet_mask="255.255.255.0",
            description="LAN",
            shutdown=False,
        )
        output = generate_interface_config(iface)
        assert "interface GigabitEthernet0/0" in output
        assert "ip address 192.168.1.1 255.255.255.0" in output
        assert "description LAN" in output
        assert "no shutdown" in output
        assert output.endswith("!")

    def test_switch_port_access_mode(self):
        iface = InterfaceConfig(
            name="FastEthernet0/1",
            switchport_mode="access",
            vlan=10,
            shutdown=True,
        )
        output = generate_interface_config(iface)
        assert "switchport mode access" in output
        assert "switchport access vlan 10" in output
        assert " shutdown" in output
        assert "no shutdown" not in output

    def test_trunk_port(self):
        iface = InterfaceConfig(
            name="GigabitEthernet0/1",
            switchport_mode="trunk",
            native_vlan=99,
            allowed_vlans=[10, 20, 30],
            shutdown=False,
        )
        output = generate_interface_config(iface)
        assert "switchport mode trunk" in output
        assert "switchport trunk native vlan 99" in output
        assert "switchport trunk allowed vlan 10,20,30" in output

    def test_speed_and_duplex(self):
        iface = InterfaceConfig(name="Fa0/1", speed="100", duplex="full", shutdown=True)
        output = generate_interface_config(iface)
        assert "speed 100" in output
        assert "duplex full" in output

    def test_indentation(self):
        iface = InterfaceConfig(name="Gi0/0", ip_address="10.0.0.1",
                                subnet_mask="255.255.255.0", shutdown=False)
        lines = generate_interface_config(iface).split("\n")
        assert lines[0].startswith("interface ")  # no indent
        for line in lines[1:-1]:  # between interface and !
            assert line.startswith(" ")  # indented


# ---------------------------------------------------------------------------
# generate_vlan_config
# ---------------------------------------------------------------------------

class TestGenerateVlanConfig:
    def test_basic_vlans(self):
        vlans = [
            VlanConfig(vlan_id=10, name="SALES"),
            VlanConfig(vlan_id=20, name="ENGINEERING", description="Eng VLAN"),
        ]
        output = generate_vlan_config(vlans)
        assert "vlan 10" in output
        assert "name SALES" in output
        assert "vlan 20" in output
        assert "description Eng VLAN" in output

    def test_empty_vlans(self):
        assert generate_vlan_config([]) == ""


# ---------------------------------------------------------------------------
# generate_ospf_config
# ---------------------------------------------------------------------------

class TestGenerateOspfConfig:
    def test_ospf_with_networks(self):
        ospf = OspfConfig(
            process_id=1,
            router_id="1.1.1.1",
            networks=[("192.168.1.0", "0.0.0.255", 0), ("10.0.0.0", "0.0.0.3", 1)],
        )
        output = generate_ospf_config(ospf)
        assert "router ospf 1" in output
        assert "router-id 1.1.1.1" in output
        assert "network 192.168.1.0 0.0.0.255 area 0" in output
        assert "network 10.0.0.0 0.0.0.3 area 1" in output
        assert output.endswith("!")

    def test_ospf_no_router_id(self):
        ospf = OspfConfig(process_id=10, networks=[])
        output = generate_ospf_config(ospf)
        assert "router-id" not in output


# ---------------------------------------------------------------------------
# generate_eigrp_config
# ---------------------------------------------------------------------------

class TestGenerateEigrpConfig:
    def test_eigrp_basic(self):
        eigrp = EigrpConfig(as_number=100, networks=["10.0.0.0", "172.16.0.0"])
        output = generate_eigrp_config(eigrp)
        assert "router eigrp 100" in output
        assert "network 10.0.0.0" in output
        assert "network 172.16.0.0" in output
        assert "no auto-summary" in output

    def test_eigrp_with_auto_summary(self):
        eigrp = EigrpConfig(as_number=200, networks=[], auto_summary=True)
        output = generate_eigrp_config(eigrp)
        assert "no auto-summary" not in output


# ---------------------------------------------------------------------------
# generate_acl_config
# ---------------------------------------------------------------------------

class TestGenerateAclConfig:
    def test_standard_acl(self):
        acl = AclConfig(
            number_or_name=10,
            acl_type="standard",
            entries=[
                AclEntry(action="permit", protocol="ip", source="192.168.1.0",
                         source_wildcard="0.0.0.255"),
                AclEntry(action="deny", protocol="ip", source="any"),
            ],
        )
        output = generate_acl_config(acl)
        assert "access-list 10 permit 192.168.1.0 0.0.0.255" in output
        assert "access-list 10 deny any" in output

    def test_extended_named_acl(self):
        acl = AclConfig(
            number_or_name="BLOCK_HTTP",
            acl_type="extended",
            entries=[
                AclEntry(action="deny", protocol="tcp", source="any",
                         destination="any", port="80"),
                AclEntry(action="permit", protocol="ip", source="any",
                         destination="any"),
            ],
        )
        output = generate_acl_config(acl)
        assert "ip access-list extended BLOCK_HTTP" in output
        assert "deny tcp any any eq 80" in output
        assert "permit ip any any" in output

    def test_extended_numbered_acl(self):
        acl = AclConfig(
            number_or_name=100,
            acl_type="extended",
            entries=[
                AclEntry(action="permit", protocol="tcp", source="10.0.0.0",
                         source_wildcard="0.0.0.255", destination="any", port="443"),
            ],
        )
        output = generate_acl_config(acl)
        assert "access-list 100 permit tcp 10.0.0.0 0.0.0.255 any eq 443" in output


# ---------------------------------------------------------------------------
# generate_config (full device config)
# ---------------------------------------------------------------------------

class TestGenerateConfig:
    def _make_config(self):
        return DeviceConfig(
            hostname="R1",
            device_type="router",
            enable_secret="cisco123",
            domain_name="lab.local",
            dns_servers=["8.8.8.8"],
            banner_motd="Authorized access only",
            interfaces=[
                InterfaceConfig(
                    name="GigabitEthernet0/0",
                    ip_address="192.168.1.1",
                    subnet_mask="255.255.255.0",
                    shutdown=False,
                ),
            ],
            ospf=OspfConfig(process_id=1, networks=[("192.168.1.0", "0.0.0.255", 0)]),
            static_routes=[StaticRoute(destination="0.0.0.0", mask="0.0.0.0",
                                        next_hop="10.0.0.1")],
        )

    def test_hostname(self):
        output = generate_config(self._make_config())
        assert "hostname R1" in output

    def test_enable_secret(self):
        output = generate_config(self._make_config())
        assert "enable secret cisco123" in output

    def test_domain_and_dns(self):
        output = generate_config(self._make_config())
        assert "ip domain-name lab.local" in output
        assert "ip name-server 8.8.8.8" in output

    def test_banner(self):
        output = generate_config(self._make_config())
        assert "banner motd #Authorized access only#" in output

    def test_interface_included(self):
        output = generate_config(self._make_config())
        assert "interface GigabitEthernet0/0" in output

    def test_ospf_included(self):
        output = generate_config(self._make_config())
        assert "router ospf 1" in output

    def test_static_route_included(self):
        output = generate_config(self._make_config())
        assert "ip route 0.0.0.0 0.0.0.0 10.0.0.1" in output

    def test_ends_with_end(self):
        output = generate_config(self._make_config())
        assert output.strip().endswith("end")

    def test_bang_separators(self):
        output = generate_config(self._make_config())
        assert output.count("!") >= 4

    def test_minimal_config(self):
        cfg = DeviceConfig(hostname="SW1", device_type="switch")
        output = generate_config(cfg)
        assert "hostname SW1" in output
        assert "end" in output
