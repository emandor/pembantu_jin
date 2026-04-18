"""Tests for core.pkt.validator — topology validation checks."""

import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

import pytest
from core.pkt.schema import Device, Link, Topology
from core.pkt.validator import validate_topology, validate_and_report


def _dev(name, dtype="Router", model="2911", x=100, y=100):
    return Device(type=dtype, model=model, name=name, x=x, y=y)


def _link(fd, fp, td, tp):
    return Link(from_device=fd, from_port=fp, to_device=td, to_port=tp)


# ---------------------------------------------------------------------------
# validate_topology — individual error types
# ---------------------------------------------------------------------------

class TestValidateTopology:
    def test_valid_topology_no_errors(self):
        topo = Topology(
            devices=[_dev("R1"), _dev("SW1", "Switch", "2960-24TT")],
            links=[_link("R1", "GigabitEthernet0/0", "SW1", "GigabitEthernet0/1")],
        )
        assert validate_topology(topo) == []

    def test_invalid_device_type_model(self):
        topo = Topology(devices=[_dev("X", "Alien", "UFO")], links=[])
        errors = validate_topology(topo)
        assert any("unknown type/model" in e.lower() for e in errors)

    def test_duplicate_device_names(self):
        topo = Topology(
            devices=[_dev("R1"), _dev("R1")],
            links=[],
        )
        errors = validate_topology(topo)
        assert any("Duplicate" in e for e in errors)

    def test_out_of_bounds_x(self):
        topo = Topology(devices=[_dev("R1", x=-1)], links=[])
        errors = validate_topology(topo)
        assert any("out of bounds" in e for e in errors)

    def test_out_of_bounds_y(self):
        topo = Topology(devices=[_dev("R1", y=9999)], links=[])
        errors = validate_topology(topo)
        assert any("out of bounds" in e for e in errors)

    def test_link_references_unknown_device(self):
        topo = Topology(
            devices=[_dev("R1")],
            links=[_link("R1", "GigabitEthernet0/0", "GHOST", "Gi0/0")],
        )
        errors = validate_topology(topo)
        assert any("unknown" in e.lower() for e in errors)

    def test_invalid_port_for_model(self):
        topo = Topology(
            devices=[_dev("R1"), _dev("R2")],
            links=[_link("R1", "BADPORT", "R2", "GigabitEthernet0/0")],
        )
        errors = validate_topology(topo)
        assert any("invalid" in e.lower() for e in errors)

    def test_port_reuse(self):
        topo = Topology(
            devices=[_dev("R1"), _dev("R2"), _dev("R3")],
            links=[
                _link("R1", "GigabitEthernet0/0", "R2", "GigabitEthernet0/0"),
                _link("R1", "GigabitEthernet0/0", "R3", "GigabitEthernet0/1"),
            ],
        )
        errors = validate_topology(topo)
        assert any("multiple times" in e for e in errors)

    def test_duplicate_links(self):
        topo = Topology(
            devices=[_dev("R1"), _dev("R2")],
            links=[
                _link("R1", "GigabitEthernet0/0", "R2", "GigabitEthernet0/0"),
                _link("R1", "GigabitEthernet0/0", "R2", "GigabitEthernet0/0"),
            ],
        )
        errors = validate_topology(topo)
        assert any("Duplicate link" in e for e in errors)

    def test_empty_topology_valid(self):
        topo = Topology(devices=[], links=[])
        assert validate_topology(topo) == []


# ---------------------------------------------------------------------------
# validate_and_report
# ---------------------------------------------------------------------------

class TestValidateAndReport:
    def test_pass_report(self):
        topo = Topology(devices=[_dev("R1")], links=[])
        report = validate_and_report(topo)
        assert "PASSED" in report

    def test_fail_report(self):
        topo = Topology(devices=[_dev("X", "Bad", "Bad")], links=[])
        report = validate_and_report(topo)
        assert "FAILED" in report
        assert "1." in report  # numbered errors
