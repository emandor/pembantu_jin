# Network Docs Skill

## When to Use

Use this skill when the user needs to generate network documentation — topology overviews, IP addressing plans, or operational runbooks.

## Setup

```python
import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

from core.docs.topology_doc import generate_topology_doc, generate_topology_summary
from core.docs.ip_plan import generate_ip_plan, IpAssignment
from core.docs.runbook import generate_runbook, RunbookStep, common_runbooks
```

## Available Functions

| Function | Returns |
|----------|---------|
| `generate_topology_doc(name, description, devices, links)` | Full markdown topology document |
| `generate_topology_summary(devices, links)` | One-paragraph summary |
| `generate_ip_plan(assignments, network_name)` | Markdown IP plan with tables |
| `generate_runbook(title, steps, author, revision)` | Markdown runbook |
| `common_runbooks()` | Dict of pre-built step lists: `initial_router_setup`, `vlan_configuration`, `ospf_setup`, `backup_config` |

## Quick Examples

### Topology Documentation
```python
devices = [
    {"name": "R1", "type": "Router", "model": "2911", "x": 500, "y": 100},
    {"name": "SW1", "type": "Switch", "model": "2960-24TT", "x": 500, "y": 300},
]
links = [
    {"from_device": "R1", "from_port": "GigabitEthernet0/0",
     "to_device": "SW1", "to_port": "GigabitEthernet0/1"},
]
print(generate_topology_doc("Campus Network", "Two-tier design", devices, links))
```

### IP Addressing Plan
```python
assignments = [
    IpAssignment(device="R1", interface="Gi0/0", ip_address="10.0.1.1",
                 subnet_mask="255.255.255.0", description="LAN gateway", vlan=10),
    IpAssignment(device="R1", interface="Gi0/1", ip_address="10.0.2.1",
                 subnet_mask="255.255.255.0", description="WAN link"),
]
print(generate_ip_plan(assignments, network_name="HQ"))
```

### Runbook from Template
```python
templates = common_runbooks()
steps = templates["ospf_setup"]
print(generate_runbook("OSPF Deployment", steps, author="NetOps"))
```

### Custom Runbook
```python
steps = [
    RunbookStep(step_number=1, title="Check interface status",
                commands=["show ip interface brief"], expected_output="All up/up"),
    RunbookStep(step_number=2, title="Verify routing",
                commands=["show ip route"], notes="Confirm default route exists"),
]
print(generate_runbook("Health Check", steps))
```
