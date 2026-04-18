"""Generate operational runbook templates."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class RunbookStep:
    """A single step in an operational runbook."""

    step_number: int
    title: str
    commands: list[str] = field(default_factory=list)
    expected_output: str | None = None
    notes: str | None = None


def generate_runbook(
    title: str,
    steps: list[RunbookStep],
    author: str = "",
    revision: str = "1.0",
) -> str:
    """Return a markdown operational runbook.

    Parameters
    ----------
    title:
        Runbook title.
    steps:
        Ordered list of runbook steps.
    author:
        Optional author name shown in the header.
    revision:
        Document revision string.
    """
    sections: list[str] = []

    # --- Header ---
    sections.append(f"# Runbook: {title}\n")
    if author:
        sections.append(f"**Author:** {author}  ")
    sections.append(f"**Revision:** {revision}  ")
    sections.append(
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
    )
    sections.append("---\n")

    # --- Steps ---
    for step in steps:
        sections.append(f"## Step {step.step_number}: {step.title}\n")

        if step.commands:
            sections.append("```")
            for cmd in step.commands:
                sections.append(cmd)
            sections.append("```\n")

        if step.expected_output:
            sections.append(f"**Expected output:** {step.expected_output}\n")

        if step.notes:
            sections.append(f"> **Note:** {step.notes}\n")

    return "\n".join(sections)


def common_runbooks() -> dict[str, list[RunbookStep]]:
    """Return pre-built runbook templates for common operations."""
    return {
        "initial_router_setup": [
            RunbookStep(
                step_number=1,
                title="Enter privileged EXEC mode",
                commands=["enable"],
                expected_output="Router#",
            ),
            RunbookStep(
                step_number=2,
                title="Enter global configuration mode",
                commands=["configure terminal"],
                expected_output="Router(config)#",
            ),
            RunbookStep(
                step_number=3,
                title="Set hostname",
                commands=["hostname R1"],
                expected_output="R1(config)#",
            ),
            RunbookStep(
                step_number=4,
                title="Configure enable secret",
                commands=["enable secret class"],
                notes="Replace 'class' with a strong password.",
            ),
            RunbookStep(
                step_number=5,
                title="Configure console line",
                commands=[
                    "line console 0",
                    "password cisco",
                    "login",
                    "exit",
                ],
                notes="Replace 'cisco' with a strong password.",
            ),
            RunbookStep(
                step_number=6,
                title="Save configuration",
                commands=["end", "copy running-config startup-config"],
                expected_output="[OK]",
            ),
        ],
        "vlan_configuration": [
            RunbookStep(
                step_number=1,
                title="Enter privileged EXEC mode",
                commands=["enable"],
                expected_output="Switch#",
            ),
            RunbookStep(
                step_number=2,
                title="Enter global configuration mode",
                commands=["configure terminal"],
                expected_output="Switch(config)#",
            ),
            RunbookStep(
                step_number=3,
                title="Create VLAN",
                commands=["vlan 10", "name SALES", "exit"],
                expected_output="Switch(config)#",
                notes="Repeat for each VLAN required.",
            ),
            RunbookStep(
                step_number=4,
                title="Assign ports to VLAN",
                commands=[
                    "interface range FastEthernet0/1-12",
                    "switchport mode access",
                    "switchport access vlan 10",
                    "exit",
                ],
                notes="Adjust interface range as needed.",
            ),
            RunbookStep(
                step_number=5,
                title="Verify VLANs",
                commands=["end", "show vlan brief"],
                expected_output="VLAN 10 listed with assigned ports.",
            ),
        ],
        "ospf_setup": [
            RunbookStep(
                step_number=1,
                title="Enter router OSPF configuration",
                commands=["enable", "configure terminal", "router ospf 1"],
                expected_output="Router(config-router)#",
            ),
            RunbookStep(
                step_number=2,
                title="Set router ID",
                commands=["router-id 1.1.1.1"],
                notes="Use a unique router ID for each OSPF router.",
            ),
            RunbookStep(
                step_number=3,
                title="Advertise networks",
                commands=[
                    "network 192.168.1.0 0.0.0.255 area 0",
                    "network 10.0.0.0 0.0.0.3 area 0",
                ],
                notes="Adjust networks and wildcard masks for your topology.",
            ),
            RunbookStep(
                step_number=4,
                title="Verify OSPF neighbours",
                commands=["end", "show ip ospf neighbor"],
                expected_output="Neighbour table shows adjacent routers.",
            ),
        ],
        "backup_config": [
            RunbookStep(
                step_number=1,
                title="Enter privileged EXEC mode",
                commands=["enable"],
                expected_output="Router#",
            ),
            RunbookStep(
                step_number=2,
                title="Display running configuration",
                commands=["show running-config"],
                expected_output="Full running configuration output.",
                notes="Copy output to a text file for backup.",
            ),
            RunbookStep(
                step_number=3,
                title="Save to startup configuration",
                commands=["copy running-config startup-config"],
                expected_output="[OK]",
            ),
            RunbookStep(
                step_number=4,
                title="Backup to TFTP server (optional)",
                commands=["copy running-config tftp:"],
                expected_output="Address or name of remote host prompt.",
                notes="Requires a reachable TFTP server.",
            ),
        ],
    }
