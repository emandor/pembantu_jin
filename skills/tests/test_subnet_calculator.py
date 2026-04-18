"""Comprehensive tests for the subnet calculator and visualizer modules."""

import sys

sys.path.insert(0, "/Users/mac-098183/tools/skills")

import ipaddress

import pytest

from core.subnet.calculator import (
    SubnetInfo,
    is_overlap,
    split_subnet,
    subnet_info,
    summarize_routes,
    supernet,
    vlsm_allocate,
)
from core.subnet.visualizer import address_map, subnet_table, vlsm_table


# ── subnet_info ──────────────────────────────────────────────────────────


class TestSubnetInfo:
    """Tests for the subnet_info function across various prefix lengths."""

    def test_slash_24(self):
        info = subnet_info("192.168.1.0/24")
        assert info.network == "192.168.1.0/24"
        assert info.broadcast == "192.168.1.255"
        assert info.first_host == "192.168.1.1"
        assert info.last_host == "192.168.1.254"
        assert info.netmask == "255.255.255.0"
        assert info.wildcard == "0.0.0.255"
        assert info.prefix_length == 24
        assert info.total_hosts == 256
        assert info.usable_hosts == 254

    def test_slash_16(self):
        info = subnet_info("10.0.0.0/16")
        assert info.network == "10.0.0.0/16"
        assert info.broadcast == "10.0.255.255"
        assert info.first_host == "10.0.0.1"
        assert info.last_host == "10.0.255.254"
        assert info.netmask == "255.255.0.0"
        assert info.wildcard == "0.0.255.255"
        assert info.prefix_length == 16
        assert info.total_hosts == 65536
        assert info.usable_hosts == 65534

    def test_slash_30(self):
        info = subnet_info("172.16.0.0/30")
        assert info.network == "172.16.0.0/30"
        assert info.broadcast == "172.16.0.3"
        assert info.first_host == "172.16.0.1"
        assert info.last_host == "172.16.0.2"
        assert info.netmask == "255.255.255.252"
        assert info.wildcard == "0.0.0.3"
        assert info.prefix_length == 30
        assert info.total_hosts == 4
        assert info.usable_hosts == 2

    def test_slash_32(self):
        info = subnet_info("10.1.1.1/32")
        assert info.network == "10.1.1.1/32"
        assert info.broadcast == "10.1.1.1"
        assert info.first_host == "10.1.1.1"
        assert info.last_host == "10.1.1.1"
        assert info.netmask == "255.255.255.255"
        assert info.wildcard == "0.0.0.0"
        assert info.prefix_length == 32
        assert info.total_hosts == 1
        assert info.usable_hosts == 1

    def test_strict_false_allows_host_bits(self):
        """subnet_info should accept addresses with host bits set."""
        info = subnet_info("192.168.1.100/24")
        assert info.network == "192.168.1.0/24"

    def test_slash_31_point_to_point(self):
        info = subnet_info("10.0.0.0/31")
        assert info.total_hosts == 2
        assert info.usable_hosts == 2
        assert info.first_host == "10.0.0.0"
        assert info.last_host == "10.0.0.1"


# ── split_subnet ─────────────────────────────────────────────────────────


class TestSplitSubnet:
    """Tests for splitting a network into smaller subnets."""

    def test_split_24_into_26s(self):
        result = split_subnet("192.168.1.0/24", 26)
        assert len(result) == 4
        for sub in result:
            assert sub.prefix_length == 26
            assert sub.total_hosts == 64
            assert sub.usable_hosts == 62

    def test_split_16_into_24s(self):
        result = split_subnet("10.0.0.0/16", 24)
        assert len(result) == 256
        assert result[0].network == "10.0.0.0/24"
        assert result[-1].network == "10.0.255.0/24"

    def test_split_raises_on_invalid_prefix(self):
        with pytest.raises(ValueError, match="must be larger"):
            split_subnet("192.168.1.0/24", 24)
        with pytest.raises(ValueError, match="must be larger"):
            split_subnet("192.168.1.0/24", 16)


# ── vlsm_allocate ────────────────────────────────────────────────────────


class TestVlsmAllocate:
    """Tests for VLSM (Variable Length Subnet Masking) allocation."""

    def test_basic_allocation(self):
        result = vlsm_allocate("192.168.1.0/24", [50, 30, 10])
        assert len(result) == 3
        # Sorted largest-first: 50, 30, 10
        assert result[0].usable_hosts >= 50
        assert result[1].usable_hosts >= 30
        assert result[2].usable_hosts >= 10

    def test_no_overlaps(self):
        result = vlsm_allocate("192.168.1.0/24", [50, 30, 10])
        networks = [ipaddress.ip_network(s.network, strict=False) for s in result]
        for i in range(len(networks)):
            for j in range(i + 1, len(networks)):
                assert not networks[i].overlaps(networks[j]), (
                    f"Subnets overlap: {networks[i]} and {networks[j]}"
                )

    def test_subnets_fit_in_parent(self):
        parent = ipaddress.ip_network("192.168.1.0/24")
        result = vlsm_allocate("192.168.1.0/24", [50, 30, 10])
        for s in result:
            net = ipaddress.ip_network(s.network, strict=False)
            assert int(net.network_address) >= int(parent.network_address)
            assert int(net.broadcast_address) <= int(parent.broadcast_address)

    def test_raises_when_too_small(self):
        with pytest.raises(ValueError, match="too small"):
            vlsm_allocate("192.168.1.0/28", [100, 100])

    def test_single_requirement(self):
        result = vlsm_allocate("10.0.0.0/24", [200])
        assert len(result) == 1
        assert result[0].usable_hosts >= 200


# ── supernet ─────────────────────────────────────────────────────────────


class TestSupernet:
    """Tests for finding the smallest covering supernet."""

    def test_two_contiguous_24s(self):
        result = supernet(["192.168.0.0/24", "192.168.1.0/24"])
        net = ipaddress.ip_network(result, strict=False)
        # Must contain both /24s
        assert ipaddress.ip_address("192.168.0.0") in net
        assert ipaddress.ip_address("192.168.1.255") in net

    def test_four_contiguous_24s(self):
        result = supernet([
            "10.0.0.0/24", "10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"
        ])
        net = ipaddress.ip_network(result, strict=False)
        assert net.prefixlen <= 22
        assert ipaddress.ip_address("10.0.0.0") in net
        assert ipaddress.ip_address("10.0.3.255") in net

    def test_single_network(self):
        result = supernet(["10.0.0.0/24"])
        assert result == "10.0.0.0/24"

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            supernet([])


# ── is_overlap ───────────────────────────────────────────────────────────


class TestIsOverlap:
    """Tests for network overlap detection."""

    def test_overlapping_networks(self):
        assert is_overlap("192.168.1.0/24", "192.168.1.128/25") is True

    def test_non_overlapping_networks(self):
        assert is_overlap("192.168.1.0/24", "192.168.2.0/24") is False

    def test_identical_networks(self):
        assert is_overlap("10.0.0.0/8", "10.0.0.0/8") is True

    def test_supernet_contains_subnet(self):
        assert is_overlap("10.0.0.0/8", "10.1.2.0/24") is True

    def test_adjacent_non_overlapping(self):
        assert is_overlap("192.168.0.0/24", "192.168.1.0/24") is False


# ── summarize_routes ─────────────────────────────────────────────────────


class TestSummarizeRoutes:
    """Tests for route summarization."""

    def test_two_contiguous_24s(self):
        result = summarize_routes(["192.168.0.0/24", "192.168.1.0/24"])
        assert len(result) == 1
        assert result[0] == "192.168.0.0/23"

    def test_four_contiguous_24s(self):
        result = summarize_routes([
            "10.0.0.0/24", "10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"
        ])
        assert len(result) == 1
        assert result[0] == "10.0.0.0/22"

    def test_non_contiguous(self):
        result = summarize_routes(["10.0.0.0/24", "10.0.2.0/24"])
        assert len(result) == 2

    def test_single_network(self):
        result = summarize_routes(["172.16.0.0/16"])
        assert result == ["172.16.0.0/16"]


# ── visualizer.subnet_table ──────────────────────────────────────────────


class TestSubnetTable:
    """Tests for the subnet_table visualizer."""

    def test_produces_formatted_output(self):
        subnets = [subnet_info("192.168.1.0/24"), subnet_info("10.0.0.0/16")]
        output = subnet_table(subnets)
        assert "Network" in output
        assert "Netmask" in output
        assert "192.168.1.0/24" in output
        assert "10.0.0.0/16" in output
        assert "|" in output  # table formatting

    def test_with_descriptions(self):
        subnets = [subnet_info("192.168.1.0/24")]
        output = subnet_table(subnets, descriptions=["LAN segment"])
        assert "LAN segment" in output

    def test_empty_list(self):
        output = subnet_table([])
        assert "Network" in output  # headers still present


# ── visualizer.vlsm_table ───────────────────────────────────────────────


class TestVlsmTable:
    """Tests for the vlsm_table visualizer."""

    def test_produces_table_with_names(self):
        allocations = [("Sales", 50), ("IT", 30), ("Mgmt", 10)]
        output = vlsm_table("192.168.1.0/24", allocations)
        assert "Sales" in output
        assert "IT" in output
        assert "Mgmt" in output
        assert "Name" in output
        assert "Parent" in output

    def test_summary_line(self):
        allocations = [("Dept", 20)]
        output = vlsm_table("192.168.1.0/24", allocations)
        assert "Remaining" in output
        assert "Used" in output


# ── visualizer.address_map ───────────────────────────────────────────────


class TestAddressMap:
    """Tests for the address_map visualizer."""

    def test_produces_output(self):
        subnets = split_subnet("192.168.1.0/24", 26)
        output = address_map("192.168.1.0/24", subnets)
        assert "Address Map" in output
        assert "192.168.1.0/24" in output
        assert "#" in output  # allocated blocks
        assert "Legend" in output

    def test_shows_free_space(self):
        subnets = [subnet_info("192.168.1.0/26")]
        output = address_map("192.168.1.0/24", subnets)
        assert "Free" in output
