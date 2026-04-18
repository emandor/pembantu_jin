"""End-to-end integration tests combining multiple modules."""

import sys

sys.path.insert(0, "/Users/mac-098183/tools/skills")

import ipaddress

import pytest

from core.config.ios_generator import generate_config, generate_interface_config
from core.config.models import DeviceConfig, InterfaceConfig, OspfConfig
from core.pkt.generator import TopologyGenerator, from_dict, from_template
from core.pkt.schema import Device, Link, Topology
from core.pkt.validator import validate_topology
from core.subnet.calculator import (
    is_overlap,
    split_subnet,
    subnet_info,
    vlsm_allocate,
)
from core.subnet.visualizer import address_map, subnet_table, vlsm_table


class TestTopologyToConfigToSubnet:
    """Create a topology, generate IOS configs, calculate subnets — verify consistency."""

    def test_end_to_end_topology_config_subnet(self):
        # 1. Build a small topology
        gen = TopologyGenerator(name="Integration Test")
        gen.add_device(Device(type="Router", model="2911", name="R1", x=100, y=100))
        gen.add_device(Device(type="Router", model="2911", name="R2", x=300, y=100))
        gen.add_device(Device(type="Switch", model="2960-24TT", name="SW1", x=200, y=300))
        gen.add_link(Link(
            from_device="R1", from_port="GigabitEthernet0/0",
            to_device="SW1", to_port="GigabitEthernet0/1",
        ))
        gen.add_link(Link(
            from_device="R2", from_port="GigabitEthernet0/0",
            to_device="SW1", to_port="GigabitEthernet0/2",
        ))

        # Validate topology
        errors = gen.validate()
        assert errors == [], f"Topology validation errors: {errors}"

        # 2. Build XML
        xml = gen.build_xml()
        assert "<pktx" in xml
        assert "R1" in xml
        assert "R2" in xml
        assert "SW1" in xml

        # 3. Calculate subnets for this network
        network = "192.168.0.0/24"
        subnets = split_subnet(network, 30)
        assert len(subnets) > 0

        # 4. Generate IOS configs using subnet IPs
        r1_ip = subnets[0].first_host
        r1_mask = subnets[0].netmask
        r2_ip = subnets[1].first_host
        r2_mask = subnets[1].netmask

        r1_config = DeviceConfig(
            hostname="R1",
            interfaces=[
                InterfaceConfig(
                    name="GigabitEthernet0/0",
                    ip_address=r1_ip,
                    subnet_mask=r1_mask,
                    shutdown=False,
                ),
            ],
        )
        r2_config = DeviceConfig(
            hostname="R2",
            interfaces=[
                InterfaceConfig(
                    name="GigabitEthernet0/0",
                    ip_address=r2_ip,
                    subnet_mask=r2_mask,
                    shutdown=False,
                ),
            ],
        )

        r1_output = generate_config(r1_config)
        r2_output = generate_config(r2_config)

        # Verify IPs from subnets appear in configs
        assert r1_ip in r1_output
        assert r2_ip in r2_output
        assert "hostname R1" in r1_output
        assert "hostname R2" in r2_output


class TestAllTemplates:
    """Load each template, validate it, and build XML."""

    @pytest.mark.parametrize("template_name", ["star", "linear", "hierarchical", "mesh"])
    def test_template_load_validate_build(self, template_name):
        gen = from_template(template_name)
        errors = gen.validate()
        assert errors == [], f"Template '{template_name}' validation errors: {errors}"
        xml = gen.build_xml()
        assert "<?xml" in xml
        assert "<pktx" in xml
        assert "<devices>" in xml
        assert "<links>" in xml


class TestHierarchicalTopologyDocumentation:
    """Generate a hierarchical topology, create an IP plan, generate docs."""

    def test_hierarchical_ip_plan_documentation(self):
        # 1. Load hierarchical template
        gen = from_template("hierarchical")
        topology = gen.topology
        device_names = [d.name for d in topology.devices]

        # 2. Create an IP plan via VLSM
        # One subnet per link or segment — allocate for device groups
        allocations = [("Core", 6), ("Distribution", 14), ("Access", 30)]
        table_output = vlsm_table("10.0.0.0/24", allocations)

        # 3. Verify documentation contains expected info
        assert "Core" in table_output
        assert "Distribution" in table_output
        assert "Access" in table_output
        assert "Parent" in table_output

        # 4. Verify device names from topology
        assert "CR1" in device_names
        assert "CR2" in device_names
        assert "DSW1" in device_names

        # 5. Generate configs for core routers and verify
        subnet_core = vlsm_allocate("10.0.0.0/24", [6, 14, 30])
        core_ip = subnet_core[0].first_host
        core_mask = subnet_core[0].netmask

        config = DeviceConfig(
            hostname="CR1",
            interfaces=[
                InterfaceConfig(
                    name="GigabitEthernet0/0",
                    ip_address=core_ip,
                    subnet_mask=core_mask,
                    description="Core uplink",
                    shutdown=False,
                ),
            ],
        )
        output = generate_config(config)
        assert "CR1" in output
        assert core_ip in output
        assert "Core uplink" in output


class TestVlsmToIosConfig:
    """VLSM allocate subnets, generate IOS configs with those IPs."""

    def test_vlsm_ips_in_config(self):
        # 1. Allocate subnets
        subnets = vlsm_allocate("172.16.0.0/24", [60, 30, 10])
        assert len(subnets) == 3

        # 2. Build IOS configs using allocated IPs
        configs_output = []
        for i, sub in enumerate(subnets):
            config = DeviceConfig(
                hostname=f"R{i+1}",
                interfaces=[
                    InterfaceConfig(
                        name="GigabitEthernet0/0",
                        ip_address=sub.first_host,
                        subnet_mask=sub.netmask,
                        shutdown=False,
                    ),
                ],
                ospf=OspfConfig(
                    process_id=1,
                    networks=[(sub.network.split("/")[0], sub.wildcard, 0)],
                ),
            )
            output = generate_config(config)
            configs_output.append(output)

        # 3. Verify IPs appear in config output
        for i, sub in enumerate(subnets):
            assert sub.first_host in configs_output[i]
            assert sub.netmask in configs_output[i]
            assert f"hostname R{i+1}" in configs_output[i]
            assert "router ospf 1" in configs_output[i]

    def test_no_overlaps_in_vlsm_configs(self):
        """Verify that IPs assigned to different routers don't overlap."""
        subnets = vlsm_allocate("10.0.0.0/24", [50, 25, 10])
        networks = [ipaddress.ip_network(s.network, strict=False) for s in subnets]
        for i in range(len(networks)):
            for j in range(i + 1, len(networks)):
                assert not networks[i].overlaps(networks[j])


class TestFromDictRoundTrip:
    """Build topology from dict, validate, export XML, verify structure."""

    def test_dict_to_xml(self):
        data = {
            "name": "DictTest",
            "devices": [
                {"type": "Router", "model": "2911", "name": "R1", "x": 100, "y": 100},
                {"type": "Switch", "model": "2960-24TT", "name": "SW1", "x": 300, "y": 300},
            ],
            "links": [
                {
                    "from_device": "R1", "from_port": "GigabitEthernet0/0",
                    "to_device": "SW1", "to_port": "GigabitEthernet0/1",
                },
            ],
        }
        gen = from_dict(data)
        errors = gen.validate()
        assert errors == []
        xml = gen.build_xml()
        assert "R1" in xml
        assert "SW1" in xml
        assert 'name="DictTest"' not in xml  # name is metadata, not in XML device attrs
        assert "GigabitEthernet0/0" in xml


class TestSubnetVisualizerWithTopology:
    """Combine subnet visualizer with topology data."""

    def test_address_map_for_topology_subnets(self):
        # Split a /24 for a 3-router topology
        subnets = split_subnet("192.168.10.0/24", 26)
        output = address_map("192.168.10.0/24", subnets)
        assert "Address Map" in output
        assert "192.168.10.0/24" in output
        assert "Subnet 0" in output

    def test_subnet_table_with_descriptions_from_devices(self):
        # Use device names as descriptions
        gen = from_template("star")
        device_names = [d.name for d in gen.topology.devices]

        subnets = split_subnet("10.0.0.0/24", 26)
        # Use first few device names as descriptions
        descs = device_names[: len(subnets)]
        output = subnet_table(subnets, descriptions=descs)
        for name in descs:
            assert name in output
