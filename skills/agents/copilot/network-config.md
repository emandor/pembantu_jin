# Network IOS Config Skill

## When to Use

Use this skill when the user needs to generate Cisco IOS CLI configuration — router/switch hostnames, interfaces, VLANs, OSPF, EIGRP, ACLs, static routes, or full running-config output.

## Setup

```python
import sys
sys.path.insert(0, '/Users/mac-098183/tools/skills')

from core.config.models import (
    DeviceConfig, InterfaceConfig, VlanConfig,
    OspfConfig, EigrpConfig, AclConfig, AclEntry, StaticRoute,
)
from core.config.ios_generator import (
    generate_config,
    generate_interface_config,
    generate_vlan_config,
    generate_ospf_config,
    generate_eigrp_config,
    generate_acl_config,
)
```

## Key Models

- **`DeviceConfig`** — top-level: `hostname`, `device_type` ("router"|"switch"), `enable_secret`, `interfaces`, `vlans`, `ospf`, `eigrp`, `acls`, `static_routes`, `banner_motd`, `domain_name`, `dns_servers`.
- **`InterfaceConfig`** — `name`, `ip_address`, `subnet_mask`, `shutdown`, `switchport_mode`, `vlan`, etc.
- **`OspfConfig`** — `process_id`, `router_id`, `networks` (list of `(network, wildcard, area)` tuples).
- **`AclConfig`** — `number_or_name`, `entries` (list of `AclEntry`), `acl_type` ("standard"|"extended").

## Quick Example

```python
config = DeviceConfig(
    hostname="R1",
    device_type="router",
    enable_secret="class",
    interfaces=[
        InterfaceConfig(name="GigabitEthernet0/0", ip_address="192.168.1.1",
                        subnet_mask="255.255.255.0", shutdown=False),
    ],
    ospf=OspfConfig(
        process_id=1,
        router_id="1.1.1.1",
        networks=[("192.168.1.0", "0.0.0.255", 0)],
    ),
)
print(generate_config(config))
```

### Generate a Single Interface Block

```python
iface = InterfaceConfig(name="FastEthernet0/1", switchport_mode="access", vlan=10, shutdown=False)
print(generate_interface_config(iface))
```
