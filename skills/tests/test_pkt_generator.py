"""Tests for core.pkt.generator — TopologyGenerator and convenience constructors."""

import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

import os
import xml.etree.ElementTree as ET
import zlib

import pytest
from core.pkt.schema import Device, Link
from core.pkt.generator import (
    TopologyGenerator, from_dict, from_template, quick_topology,
)


# ---------------------------------------------------------------------------
# TopologyGenerator basics
# ---------------------------------------------------------------------------

class TestTopologyGenerator:
    def test_add_device(self):
        gen = TopologyGenerator(name="T1")
        gen.add_device(Device(type="Router", model="2911", name="R1", x=100, y=200))
        assert len(gen.topology.devices) == 1
        assert gen.topology.devices[0].name == "R1"

    def test_add_link(self):
        gen = TopologyGenerator()
        gen.add_link(Link(from_device="R1", from_port="Gi0/0",
                          to_device="SW1", to_port="Gi0/1"))
        assert len(gen.topology.links) == 1

    def test_validate_returns_errors_for_invalid(self):
        gen = TopologyGenerator()
        gen.add_device(Device(type="Bad", model="Bad", name="X", x=0, y=0))
        errors = gen.validate()
        assert len(errors) > 0

    def test_validate_returns_empty_for_valid(self):
        gen = TopologyGenerator()
        gen.add_device(Device(type="Router", model="2911", name="R1", x=100, y=100))
        gen.add_device(Device(type="Switch", model="2960-24TT", name="SW1", x=300, y=100))
        gen.add_link(Link(from_device="R1", from_port="GigabitEthernet0/0",
                          to_device="SW1", to_port="GigabitEthernet0/1"))
        assert gen.validate() == []


# ---------------------------------------------------------------------------
# build_xml
# ---------------------------------------------------------------------------

class TestBuildXml:
    def _make_gen(self):
        gen = TopologyGenerator(name="TestTopo", version="8.0")
        gen.add_device(Device(type="Router", model="2911", name="R1", x=100, y=200))
        gen.add_device(Device(type="Switch", model="2960-24TT", name="SW1", x=300, y=200))
        gen.add_link(Link(from_device="R1", from_port="GigabitEthernet0/0",
                          to_device="SW1", to_port="GigabitEthernet0/1"))
        return gen

    def test_produces_valid_xml(self):
        xml_str = self._make_gen().build_xml()
        root = ET.fromstring(xml_str)
        assert root.tag == "pktx"

    def test_version_attribute(self):
        root = ET.fromstring(self._make_gen().build_xml())
        assert root.attrib["version"] == "8.0"

    def test_devices_element(self):
        root = ET.fromstring(self._make_gen().build_xml())
        devices = root.find("devices")
        assert devices is not None
        assert len(devices.findall("device")) == 2

    def test_links_element(self):
        root = ET.fromstring(self._make_gen().build_xml())
        links = root.find("links")
        assert links is not None
        assert len(links.findall("link")) == 1

    def test_device_attributes(self):
        root = ET.fromstring(self._make_gen().build_xml())
        dev = root.find("devices/device[@name='R1']")
        assert dev is not None
        assert dev.attrib["type"] == "Router"
        assert dev.attrib["model"] == "2911"
        assert dev.attrib["x"] == "100"


# ---------------------------------------------------------------------------
# save / decompress round-trip
# ---------------------------------------------------------------------------

class TestSave:
    def test_save_creates_decompressible_file(self):
        gen = TopologyGenerator()
        gen.add_device(Device(type="PC", model="PC", name="PC1", x=100, y=100))
        filepath = "tests/_test_output.pkt"
        try:
            gen.save(filepath)
            assert os.path.exists(filepath)
            compressed = open(filepath, "rb").read()
            xml_bytes = zlib.decompress(compressed)
            root = ET.fromstring(xml_bytes)
            assert root.tag == "pktx"
            assert root.find("devices/device[@name='PC1']") is not None
        finally:
            if os.path.exists(filepath):
                os.remove(filepath)

    def test_save_raises_on_invalid_topology(self):
        gen = TopologyGenerator()
        gen.add_device(Device(type="Bad", model="Bad", name="X", x=0, y=0))
        with pytest.raises(ValueError, match="validation error"):
            gen.save("tests/_should_not_exist.pkt")


# ---------------------------------------------------------------------------
# from_dict
# ---------------------------------------------------------------------------

class TestFromDict:
    def test_basic_dict(self):
        data = {
            "name": "DictTopo",
            "devices": [
                {"type": "Router", "model": "2911", "name": "R1", "x": 100, "y": 200},
            ],
            "links": [],
        }
        gen = from_dict(data)
        assert gen.topology.name == "DictTopo"
        assert len(gen.topology.devices) == 1
        assert gen.topology.devices[0].x == 100.0

    def test_with_links(self):
        data = {
            "devices": [
                {"type": "Router", "model": "2911", "name": "R1"},
                {"type": "Switch", "model": "2960-24TT", "name": "SW1"},
            ],
            "links": [
                {"from_device": "R1", "from_port": "GigabitEthernet0/0",
                 "to_device": "SW1", "to_port": "GigabitEthernet0/1"},
            ],
        }
        gen = from_dict(data)
        assert len(gen.topology.links) == 1

    def test_defaults(self):
        gen = from_dict({"devices": [], "links": []})
        assert gen.topology.name == "Topology"


# ---------------------------------------------------------------------------
# from_template
# ---------------------------------------------------------------------------

class TestFromTemplate:
    @pytest.mark.parametrize("template_name", ["star", "linear", "mesh", "hierarchical"])
    def test_loads_template(self, template_name):
        gen = from_template(template_name)
        assert len(gen.topology.devices) > 0

    def test_star_template_details(self):
        gen = from_template("star")
        names = {d.name for d in gen.topology.devices}
        assert "SW1" in names
        assert len(gen.topology.links) == 4

    def test_nonexistent_template_raises(self):
        with pytest.raises(FileNotFoundError):
            from_template("does_not_exist")


# ---------------------------------------------------------------------------
# quick_topology
# ---------------------------------------------------------------------------

class TestQuickTopology:
    def test_linear_quick(self):
        specs = [
            {"type": "Router", "model": "2911", "name": "R1"},
            {"type": "Router", "model": "2911", "name": "R2"},
            {"type": "Router", "model": "2911", "name": "R3"},
        ]
        gen = quick_topology("linear", specs)
        assert len(gen.topology.devices) == 3
        assert len(gen.topology.links) == 2  # sequential connections

    def test_star_quick(self):
        specs = [
            {"type": "Switch", "model": "2960-24TT", "name": "SW1"},
            {"type": "PC", "model": "PC", "name": "PC1"},
            {"type": "PC", "model": "PC", "name": "PC2"},
        ]
        gen = quick_topology("star", specs)
        assert len(gen.topology.devices) == 3

    def test_devices_have_coordinates(self):
        specs = [
            {"type": "PC", "model": "PC", "name": "PC1"},
            {"type": "PC", "model": "PC", "name": "PC2"},
        ]
        gen = quick_topology("linear", specs)
        for dev in gen.topology.devices:
            assert isinstance(dev.x, (int, float))
            assert isinstance(dev.y, (int, float))
