# MetaSwarm POC

A proof-of-concept implementation of a dynamic agent swarm with a unified control plane architecture.

## Overview

This project demonstrates a scalable, containerized agent system where:
- Agents are isolated in Docker containers
- Tools are self-contained services
- A meta-controller manages agent and tool registration/discovery
- Communication happens through REST APIs

## Architecture

### Core Components

1. **Meta-Controller**
   - Manages agent and tool registration
   - Routes messages between agents and tools
   - Provides API gateway functionality

2. **Agents**
   - Independent, containerized agents
   - Discover and use tools via the meta-controller
   - Can be dynamically added/removed

3. **Tools**
   - Self-contained services
   - Register themselves with the meta-controller
   - Can be written in any language

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.8+

### Quick Start

1. Clone the repository:
   ```bash
   git clone https://github.com/YotamBG/metaswarm-poc.git
   cd metaswarm-poc
   ```

2. Start the system:
   ```bash
   cd swarm
   docker-compose up --build
   ```

3. Access the API documentation at `http://localhost:8000/docs`

## Project Structure

```
swarm/
├── agent/               # Agent implementation
├── meta-controller/     # Control plane implementation
├── tests/               # Test suite
└── tools/               # Example tools
```

## Documentation

- [Architecture Overview](docs/architecture/README.md)
- [API Documentation](docs/api.md)
- [Development Guide](docs/development.md)

## License

MIT