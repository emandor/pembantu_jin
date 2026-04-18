# Network Subnet Skill

## When to Use

Use this skill when the user needs subnet calculations, VLSM allocation, route summarization, overlap checks, or visual subnet maps.

## Setup

```python
import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

from core.subnet.calculator import (
    subnet_info, split_subnet, vlsm_allocate,
    supernet, is_overlap, summarize_routes, SubnetInfo,
)
from core.subnet.visualizer import subnet_table, vlsm_table, address_map
```

## Available Functions

| Function | Purpose |
|----------|---------|
| `subnet_info(cidr)` | Full details for a CIDR block |
| `split_subnet(cidr, new_prefix)` | Equal-size subnetting |
| `vlsm_allocate(cidr, [hosts...])` | Variable-length allocation (largest-first) |
| `supernet(networks)` | Smallest covering supernet |
| `is_overlap(net1, net2)` | Check if two networks overlap |
| `summarize_routes(networks)` | Collapse to minimum route set |
| `subnet_table(subnets, descriptions)` | ASCII table output |
| `vlsm_table(cidr, [(name, hosts)...])` | VLSM allocation table |
| `address_map(cidr, subnets)` | Visual bar-chart of address usage |

## Quick Examples

### Subnet Info
```python
info = subnet_info("192.168.1.0/24")
print(f"Usable: {info.first_host} – {info.last_host} ({info.usable_hosts} hosts)")
```

### VLSM Allocation
```python
results = vlsm_allocate("10.0.0.0/22", [200, 100, 50, 20])
print(subnet_table(results, ["HQ", "Branch1", "Branch2", "Mgmt"]))
```

### Route Summarization
```python
summary = summarize_routes(["10.0.0.0/24", "10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"])
# → ['10.0.0.0/22']
```

### Visual Address Map
```python
allocated = vlsm_allocate("172.16.0.0/16", [500, 200, 50])
print(address_map("172.16.0.0/16", allocated))
```
