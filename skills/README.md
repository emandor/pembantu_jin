# Network Skills Toolkit

A comprehensive, multi-agent-compatible network engineering toolkit for AI agents.

## Modules

| Module | Description |
|--------|-------------|
| `core/pkt` | Cisco Packet Tracer `.pkt` topology generation |
| `core/config` | IOS configuration generation via Jinja2 templates |
| `core/subnet` | IP subnetting and VLSM calculator |
| `core/troubleshoot` | Network troubleshooting helpers |
| `core/docs` | Network documentation generators |

## Usage

### As Python Library
```python
from core.pkt.generator import TopologyGenerator
from core.pkt.schema import Device, Link

gen = TopologyGenerator()
gen.add_device(Device(type="Router", model="2911", name="R1", x=500, y=100))
gen.add_device(Device(type="Switch", model="2960-24TT", name="SW1", x=500, y=300))
gen.add_link(Link(from_device="R1", from_port="GigabitEthernet0/0", to_device="SW1", to_port="GigabitEthernet0/1"))
gen.save("topology.pkt")
```

### As CLI
```bash
python -m cli.pkt_cli generate --template hierarchical --output topology.pkt
python -m cli.subnet_cli calculate 192.168.1.0/24 --vlsm 50,30,10
python -m cli.config_cli render --template ospf --router R1
```

### As AI Agent Skill
System prompts in `prompts/` and agent adapters in `agents/` for:
- GitHub Copilot CLI
- OpenAI function calling
- Claude tool_use

## Requirements
- Python 3.10+
- See `requirements.txt`
