"""ASCII visualization for subnet plans."""

from __future__ import annotations

from .calculator import SubnetInfo, subnet_info, vlsm_allocate

import ipaddress


def subnet_table(
    subnets: list[SubnetInfo],
    descriptions: list[str] | None = None,
) -> str:
    """Return a formatted ASCII table of subnet information.

    Args:
        subnets: List of SubnetInfo objects to display.
        descriptions: Optional list of description strings, one per subnet.

    Returns:
        A formatted multi-line ASCII table string.
    """
    descs = descriptions or [""] * len(subnets)
    if len(descs) < len(subnets):
        descs.extend([""] * (len(subnets) - len(descs)))

    headers = ["Network", "Netmask", "Usable Range", "Hosts", "Description"]
    rows: list[list[str]] = []
    for s, desc in zip(subnets, descs):
        usable_range = f"{s.first_host} - {s.last_host}"
        rows.append([s.network, s.netmask, usable_range, str(s.usable_hosts), desc])

    return _build_table(headers, rows)


def vlsm_table(network: str, allocations: list[tuple[str, int]]) -> str:
    """Run VLSM allocation and return a pretty table.

    Args:
        network: Parent network in CIDR notation.
        allocations: List of (name, host_count) tuples, e.g.
            [("Sales", 50), ("IT", 30), ("Mgmt", 10)].

    Returns:
        A formatted multi-line ASCII table string showing allocations.
    """
    names = [name for name, _ in allocations]
    requirements = [count for _, count in allocations]

    # VLSM sorts largest-first; keep a mapping so descriptions follow
    indexed = sorted(enumerate(requirements), key=lambda x: x[1], reverse=True)
    sorted_names = [names[i] for i, _ in indexed]
    sorted_reqs = [r for _, r in indexed]

    results = vlsm_allocate(network, sorted_reqs)

    headers = ["Name", "Needed", "Network", "Netmask", "Usable Range", "Allocated"]
    rows: list[list[str]] = []
    for name, req, s in zip(sorted_names, sorted_reqs, results):
        usable_range = f"{s.first_host} - {s.last_host}"
        rows.append([
            name,
            str(req),
            s.network,
            s.netmask,
            usable_range,
            str(s.usable_hosts),
        ])

    parent = subnet_info(network)
    used = sum(s.total_hosts for s in results)
    remaining = parent.total_hosts - used

    table = _build_table(headers, rows)
    summary = (
        f"Parent: {parent.network}  "
        f"Total: {parent.total_hosts}  "
        f"Used: {used}  "
        f"Remaining: {remaining}"
    )
    return f"{table}\n{summary}"


def address_map(network: str, subnets: list[SubnetInfo], width: int = 60) -> str:
    """Visual bar chart showing how a parent network is divided.

    Args:
        network: Parent network in CIDR notation.
        subnets: List of SubnetInfo objects allocated within the parent.
        width: Character width of the bar (default 60).

    Returns:
        A multi-line ASCII visualisation string.
    """
    parent = ipaddress.ip_network(network, strict=False)
    parent_size = parent.num_addresses
    if parent_size == 0:
        return ""

    lines: list[str] = []
    lines.append(f"Address Map: {network} ({parent_size} addresses)")
    lines.append("=" * (width + 2))

    # Build segments: allocated subnets and free gaps
    segments: list[tuple[str, int, int]] = []  # (label, start_offset, size)
    for idx, s in enumerate(subnets):
        snet = ipaddress.ip_network(s.network, strict=False)
        offset = int(snet.network_address) - int(parent.network_address)
        segments.append((f"Subnet {idx}", offset, snet.num_addresses))

    segments.sort(key=lambda x: x[1])

    # Build the full bar representation
    bar = ["."] * width

    for label, offset, size in segments:
        start_col = int(offset / parent_size * width)
        end_col = int((offset + size) / parent_size * width)
        # Ensure at least one character
        end_col = max(end_col, start_col + 1)
        for c in range(start_col, min(end_col, width)):
            bar[c] = "#"

    lines.append("|" + "".join(bar) + "|")
    lines.append(f" 0{'':>{width - 3}}{parent_size}")
    lines.append("")

    lines.append("Legend:")
    for label, offset, size in segments:
        snet_addr = ipaddress.ip_address(int(parent.network_address) + offset)
        pct = size / parent_size * 100
        lines.append(f"  [{label}] {snet_addr}/{_prefix_for_size(size)} "
                      f"({size} addr, {pct:.1f}%)")

    used = sum(s for _, _, s in segments)
    free = parent_size - used
    if free > 0:
        lines.append(f"  [Free] {free} addresses ({free / parent_size * 100:.1f}%)")

    return "\n".join(lines)


# ── Internal helpers ──────────────────────────────────────────────────────


def _prefix_for_size(size: int) -> int:
    """Return the CIDR prefix length for a given address-block size."""
    import math

    if size <= 0:
        return 32
    return 32 - int(math.log2(size))


def _build_table(headers: list[str], rows: list[list[str]]) -> str:
    """Build a simple ASCII table from headers and rows."""
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))

    def fmt_row(cells: list[str]) -> str:
        parts = [cell.ljust(w) for cell, w in zip(cells, col_widths)]
        return "| " + " | ".join(parts) + " |"

    sep = "+-" + "-+-".join("-" * w for w in col_widths) + "-+"

    lines = [sep, fmt_row(headers), sep]
    for row in rows:
        lines.append(fmt_row(row))
    lines.append(sep)
    return "\n".join(lines)
