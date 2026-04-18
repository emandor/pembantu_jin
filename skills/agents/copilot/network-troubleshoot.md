# Network Troubleshoot Skill

## When to Use

Use this skill when the user describes network symptoms, needs diagnostic command sequences, or wants a structured OSI-layer troubleshooting checklist.

## Setup

```python
import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

from core.troubleshoot.checklist import get_checklist, format_checklist, CheckItem, LAYER_NAMES
from core.troubleshoot.patterns import match_symptoms, format_diagnosis, COMMON_ISSUES
from core.troubleshoot.diagnostics import (
    connectivity_diagnostic, interface_diagnostic, routing_diagnostic,
)
```

## Modules

### Checklist — OSI-layer troubleshooting steps
```python
# All checks for Layer 3
items = get_checklist(layer=3)
print(format_checklist(items))

# Filter by category: "ospf", "vlan", "trunk", "acl", "nat", "dns", etc.
items = get_checklist(category="ospf")
```

### Pattern Matching — symptom-based diagnosis
```python
matches = match_symptoms(["ping fails", "no route"])
for pattern in matches:
    print(format_diagnosis(pattern))
```

Known issue patterns: *No connectivity*, *Intermittent connectivity*, *Slow performance*, *Can't reach remote network*, *OSPF neighbor not forming*, *VLAN issues*, *DHCP not working*, *DNS not resolving*.

### Diagnostics — command sequences
```python
# Connectivity between two IPs
cmds = connectivity_diagnostic("192.168.1.1", "10.0.0.1")

# Single interface deep-dive
cmds = interface_diagnostic("GigabitEthernet0/0")

# Routing protocol diagnosis
cmds = routing_diagnostic("ospf")     # or "eigrp", "bgp", "static", "all"
```

## Quick Example

```python
# User says: "I can't reach the server from VLAN 10"
matches = match_symptoms(["can't reach", "vlan"])
for m in matches:
    print(format_diagnosis(m))

# Generate targeted diagnostic commands
cmds = connectivity_diagnostic("192.168.10.1", "10.0.0.100")
for cmd in cmds:
    print(f"  {cmd}")
```
