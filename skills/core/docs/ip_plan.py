"""Generate IP addressing plan documentation."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass


@dataclass
class IpAssignment:
    """A single IP address assignment entry."""

    device: str
    interface: str
    ip_address: str
    subnet_mask: str
    description: str | None = None
    vlan: int | None = None


def _subnet_key(assignment: IpAssignment) -> str:
    """Derive a summary key from the IP address and subnet mask."""
    octets = assignment.ip_address.split(".")
    mask_octets = assignment.subnet_mask.split(".")
    network = ".".join(
        str(int(o) & int(m)) for o, m in zip(octets, mask_octets)
    )
    return f"{network}/{assignment.subnet_mask}"


def generate_ip_plan(
    assignments: list[IpAssignment],
    network_name: str = "Network",
) -> str:
    """Return a markdown IP addressing plan document.

    Parameters
    ----------
    assignments:
        Ordered list of IP assignment entries.
    network_name:
        Name used in the document title.
    """
    sections: list[str] = []

    # --- Title ---
    sections.append(f"# IP Addressing Plan — {network_name}\n")

    # --- Assignment table ---
    sections.append("## IP Assignments\n")
    sections.append("| Device | Interface | IP Address | Subnet Mask | VLAN | Description |")
    sections.append("|--------|-----------|------------|-------------|------|-------------|")
    for a in assignments:
        vlan = str(a.vlan) if a.vlan is not None else "—"
        desc = a.description or "—"
        sections.append(
            f"| {a.device} | {a.interface} | {a.ip_address} "
            f"| {a.subnet_mask} | {vlan} | {desc} |"
        )
    sections.append("")

    # --- Subnet summary ---
    sections.append("## Subnet Summary\n")
    subnet_groups: dict[str, list[IpAssignment]] = defaultdict(list)
    for a in assignments:
        subnet_groups[_subnet_key(a)].append(a)

    sections.append("| Subnet | Mask | Hosts |")
    sections.append("|--------|------|-------|")
    for key, members in sorted(subnet_groups.items()):
        network, mask = key.split("/", 1)
        sections.append(f"| {network} | {mask} | {len(members)} |")
    sections.append("")

    # --- Notes ---
    sections.append("## Notes\n")
    sections.append("- All addresses are statically assigned unless noted otherwise.")
    sections.append("- Verify subnet masks before deployment.")
    sections.append("")

    return "\n".join(sections)
