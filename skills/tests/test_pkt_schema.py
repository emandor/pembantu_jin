"""Tests for core.pkt.schema — dataclasses, catalogs, ports, validation."""

import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

import pytest
from core.pkt.schema import (
    Device, Link, Topology,
    DEVICE_CATALOG, PORT_MAP,
    get_ports, get_available_port,
    validate_device, validate_link,
)


# ---------------------------------------------------------------------------
# Dataclass creation
# ---------------------------------------------------------------------------

class TestDataclasses:
    def test_device_creation(self):
        d = Device(type="Router", model="2911", name="R1", x=100, y=200)
        assert d.type == "Router"
        assert d.model == "2911"
        assert d.name == "R1"
        assert d.x == 100
        assert d.y == 200
        assert d.config == {}

    def test_device_with_config(self):
        d = Device(type="PC", model="PC", name="PC1", x=0, y=0, config={"ip": "10.0.0.1"})
        assert d.config == {"ip": "10.0.0.1"}

    def test_link_creation(self):
        lk = Link(from_device="R1", from_port="Gi0/0", to_device="SW1", to_port="Gi0/1")
        assert lk.from_device == "R1"
        assert lk.from_port == "Gi0/0"
        assert lk.to_device == "SW1"
        assert lk.to_port == "Gi0/1"

    def test_topology_creation(self):
        d = Device(type="Router", model="2911", name="R1", x=0, y=0)
        lk = Link(from_device="R1", from_port="Gi0/0", to_device="R1", to_port="Gi0/1")
        t = Topology(devices=[d], links=[lk], name="Test", description="desc")
        assert len(t.devices) == 1
        assert len(t.links) == 1
        assert t.name == "Test"
        assert t.description == "desc"

    def test_topology_defaults(self):
        t = Topology(devices=[], links=[])
        assert t.name is None
        assert t.description is None


# ---------------------------------------------------------------------------
# DEVICE_CATALOG
# ---------------------------------------------------------------------------

class TestDeviceCatalog:
    @pytest.mark.parametrize("key", [
        "Router:1841", "Router:2811", "Router:2911", "Router:4331",
        "Switch:2950-24", "Switch:2960-24TT", "Switch:3560-24PS",
        "PC:PC", "Laptop:Laptop", "Server:Server",
        "Hub:Hub-PT", "Cloud:Cloud-PT",
        "Wireless:AccessPoint-PT", "Wireless:WirelessRouter-PT",
    ])
    def test_catalog_contains_expected_models(self, key):
        assert key in DEVICE_CATALOG

    def test_catalog_entry_structure(self):
        entry = DEVICE_CATALOG["Router:2911"]
        assert entry["type"] == "Router"
        assert entry["model"] == "2911"
        assert entry["category"] == "Routers"


# ---------------------------------------------------------------------------
# PORT_MAP
# ---------------------------------------------------------------------------

class TestPortMap:
    def test_2911_ports(self):
        ports = PORT_MAP["2911"]
        assert "GigabitEthernet0/0" in ports
        assert "GigabitEthernet0/1" in ports
        assert "GigabitEthernet0/2" in ports
        assert "Serial0/0/0" in ports
        assert "Serial0/0/1" in ports

    def test_2960_24tt_ports(self):
        ports = PORT_MAP["2960-24TT"]
        assert "GigabitEthernet0/1" in ports
        assert "GigabitEthernet0/2" in ports
        assert "FastEthernet0/1" in ports
        assert "FastEthernet0/24" in ports
        assert len(ports) == 26  # 2 Gig + 24 FE

    def test_pc_single_port(self):
        assert PORT_MAP["PC"] == ["FastEthernet0"]

    def test_hub_pt_ports(self):
        assert len(PORT_MAP["Hub-PT"]) == 6
        assert PORT_MAP["Hub-PT"][0] == "Port0"


# ---------------------------------------------------------------------------
# get_ports()
# ---------------------------------------------------------------------------

class TestGetPorts:
    def test_valid_model(self):
        ports = get_ports("2911")
        assert isinstance(ports, list)
        assert "GigabitEthernet0/0" in ports

    def test_returns_copy(self):
        a = get_ports("PC")
        b = get_ports("PC")
        assert a == b
        a.append("extra")
        assert "extra" not in get_ports("PC")

    def test_unknown_model_returns_empty(self):
        assert get_ports("NONEXISTENT") == []


# ---------------------------------------------------------------------------
# get_available_port()
# ---------------------------------------------------------------------------

class TestGetAvailablePort:
    def test_first_port_when_none_used(self):
        port = get_available_port("PC", set())
        assert port == "FastEthernet0"

    def test_skips_used_ports(self):
        port = get_available_port("2911", {"GigabitEthernet0/0"})
        assert port == "GigabitEthernet0/1"

    def test_returns_none_when_exhausted(self):
        all_ports = set(PORT_MAP["PC"])
        assert get_available_port("PC", all_ports) is None

    def test_unknown_model_returns_none(self):
        assert get_available_port("NONEXISTENT", set()) is None


# ---------------------------------------------------------------------------
# validate_device()
# ---------------------------------------------------------------------------

class TestValidateDevice:
    def test_valid_device_no_errors(self):
        d = Device(type="Router", model="2911", name="R1", x=100, y=200)
        assert validate_device(d) == []

    def test_invalid_type_model(self):
        d = Device(type="BadType", model="BadModel", name="X", x=0, y=0)
        errors = validate_device(d)
        assert any("Unknown device type/model" in e for e in errors)

    def test_invalid_model_port_map(self):
        d = Device(type="BadType", model="NoSuchModel", name="X", x=0, y=0)
        errors = validate_device(d)
        assert any("No port mapping" in e for e in errors)

    def test_empty_name(self):
        d = Device(type="Router", model="2911", name="", x=0, y=0)
        errors = validate_device(d)
        assert any("name must not be empty" in e for e in errors)


# ---------------------------------------------------------------------------
# validate_link()
# ---------------------------------------------------------------------------

class TestValidateLink:
    def _make_topology(self):
        return Topology(
            devices=[
                Device(type="Router", model="2911", name="R1", x=0, y=0),
                Device(type="Switch", model="2960-24TT", name="SW1", x=100, y=100),
            ],
            links=[],
        )

    def test_valid_link_no_errors(self):
        topo = self._make_topology()
        lk = Link(from_device="R1", from_port="GigabitEthernet0/0",
                   to_device="SW1", to_port="GigabitEthernet0/1")
        assert validate_link(lk, topo) == []

    def test_nonexistent_device(self):
        topo = self._make_topology()
        lk = Link(from_device="GHOST", from_port="Gi0/0",
                   to_device="SW1", to_port="GigabitEthernet0/1")
        errors = validate_link(lk, topo)
        assert any("not found" in e for e in errors)

    def test_invalid_port(self):
        topo = self._make_topology()
        lk = Link(from_device="R1", from_port="BADPORT",
                   to_device="SW1", to_port="GigabitEthernet0/1")
        errors = validate_link(lk, topo)
        assert any("not valid" in e for e in errors)
