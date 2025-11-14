# 🎯 Unified Control Plane Architecture

**Status:** ✅ **WORKING** (Phase 1 Complete)

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                  META-CONTROLLER                              │
│         (Unified Control Plane + API Gateway)                 │
│                                                               │
│  📋 Service Registries:                                       │
│     • Agent Registry (in-memory, thread-safe)                 │
│     • Tool Registry (in-memory, thread-safe)                  │
│                                                               │
│  🔀 API Gateway:                                              │
│     • Proxies tool execution requests                         │
│     • Routes: /tools/{name} → tool container                  │
│                                                               │
│  📡 Endpoints:                                                │
│     GET  /agents          → List registered agents            │
│     POST /agents/register → Register new agent                │
│     GET  /tools           → List tools (with metadata)        │
│     POST /tools/register  → Register new tool                 │
│     POST /tools/{name}    → Execute tool (proxied)            │
└──────────────────────────────────────────────────────────────┘
         ▲              ▲              ▲              ▲
         │              │              │              │
    ┌────┴───┐     ┌────┴───┐     ┌────┴───┐     ┌────┴────┐
    │Agent-α │     │Agent-β │     │Agent-γ │     │Tools    │
    │Coord   │     │Worker  │     │Analyst │     │Agent    │
    │:8001   │     │:8002   │     │:8003   │     │(future) │
    └────────┘     └────────┘     └────────┘     └─────────┘
                                                       │
                        ┌──────────────────────────────┘
                        │
              ┌─────────▼──────────┐
              │  TOOL CONTAINERS   │
              │  (one per tool)    │
              │                    │
              │  🔧 calculator     │
              │     :9001          │
              │                    │
              │  (Future tools     │
              │   added here)      │
              └────────────────────┘
```

---

## ✅ Key Achievements (Phase 1)

### **1. Prompt-Agnostic Agents**
- ✅ **Same Docker image for all agents**
- ✅ Different behavior via `SYSTEM_PROMPT` env var
- ✅ **Zero rebuilds to spawn new agents!**

**Example:**
```yaml
agent-alpha:
  image: swarm-agent-1
  environment:
    - SYSTEM_PROMPT=You are a coordinator agent...
    
agent-beta:
  image: swarm-agent-2  # Same build, different prompt!
  environment:
    - SYSTEM_PROMPT=You are a worker agent...
```

### **2. Tool Registry + Auto-Discovery**
- ✅ Tools self-register on startup
- ✅ Agents discover tools dynamically via `GET /tools`
- ✅ Tools include metadata: description, example I/O

**Tool Registration Flow:**
```python
# Tool container startup:
1. Tool starts → calls POST /tools/register with metadata
2. Meta-controller stores in tool_registry
3. Agents query GET /tools → get full catalog
```

### **3. API Gateway Pattern**
- ✅ Agents don't call tools directly
- ✅ All tool requests go through meta-controller gateway
- ✅ Meta-controller proxies to actual tool container

**Flow:**
```
Agent → POST /tools/calculator (via meta-controller)
        → Meta-controller looks up endpoint
        → Proxies to http://calculator:8080/execute
        → Returns result to agent
```

### **4. Tools as Docker Containers**
- ✅ Each tool runs as isolated container
- ✅ Tools expose REST API (`/execute` endpoint)
- ✅ Tools can be written in ANY language
- ✅ Easy to version, update, rollback (Docker tags)

---

## 🧪 Test Results

All tests passing! ✅

### **Service Health:**
```bash
✅ Meta-Controller: healthy
✅ Agent-Alpha (Coordinator): healthy
✅ Agent-Beta (Worker): healthy  
✅ Agent-Gamma (Analyst): healthy
✅ Calculator Tool: healthy
```

### **Service Registry:**
```bash
✅ 3 agents registered
✅ 1 tool registered (calculator)
✅ Agents auto-discovered tool on startup
```

### **Prompt-Agnostic Pattern:**
```bash
✅ Agent-Alpha: "You are a coordinator agent..."
✅ Agent-Beta: "You are a worker agent..."
✅ Agent-Gamma: "You are an analyst agent..."
# Same image, different prompts! 🎉
```

### **API Gateway:**
```bash
✅ Direct tool call: 100 × 25 = 2500
✅ Via gateway: Agent-Beta used calculator: 999 - 111 = 888
```

---

## 📁 Project Structure

```
swarm/
├── meta-controller/          # Unified control plane
│   ├── agent_registry.py     # Thread-safe agent registry
│   ├── tool_registry.py      # Thread-safe tool registry
│   ├── main.py               # Flask app (gateway + registries)
│   └── Dockerfile
│
├── agent/                    # Prompt-agnostic agent
│   ├── agent.py              # Reads SYSTEM_PROMPT from env
│   ├── main.py               # FastAPI wrapper
│   ├── requirements.txt
│   └── Dockerfile            # ONE image for all agents
│
├── tools/
│   └── calculator/           # Example tool
│       ├── main.py           # FastAPI + self-registration
│       ├── requirements.txt
│       └── Dockerfile
│
├── docker-compose.yml        # Orchestrates everything
└── test-dynamic-swarm.sh     # Comprehensive test suite
```

---

## 🚀 Quick Start

```bash
# Start the swarm
cd swarm
docker compose up -d

# Wait for services (30s)
sleep 30

# Check agents
curl http://localhost:6000/agents | jq .

# Check tools
curl http://localhost:6000/tools | jq .

# Use a tool
curl http://localhost:6000/tools/calculator \
  -H "Content-Type: application/json" \
  -d '{"a": 10, "b": 5, "operation": "add"}' | jq .

# Agent uses tool
curl http://localhost:8002/use-tool \
  -H "Content-Type: application/json" \
  -d '{"tool_name": "calculator", "input_data": {"a": 50, "b": 10, "operation": "divide"}}' | jq .
```

---

## 🎯 Why This Architecture?

### **1. No Code Injection**
❌ **Old way:** Generate Python code → `eval()` → dangerous!  
✅ **Our way:** Tools are isolated containers with REST APIs

### **2. Language Agnostic**
- Calculator in Python
- Future scraper in Node.js
- Future compiler in Go
- **Doesn't matter!** Just needs a REST API

### **3. Easy Versioning**
```bash
# Update a tool:
docker build -t meta-foodie/calculator:v2 .
docker push meta-foodie/calculator:v2

# Rollback:
docker run meta-foodie/calculator:v1
```

### **4. Dynamic Discovery**
- No hardcoded tool lists
- Agents query registry at runtime
- Add tool → agents automatically see it

### **5. Centralized Control**
- Meta-controller knows all agents + tools
- Easy monitoring, logging, rate limiting
- Single point for security policies

---

## 📊 Current Capabilities

| Feature | Status | Notes |
|---------|--------|-------|
| Agent Registry | ✅ Working | In-memory, thread-safe |
| Tool Registry | ✅ Working | In-memory, thread-safe |
| API Gateway | ✅ Working | Proxies tool execution |
| Prompt-Agnostic Agents | ✅ Working | Same image, different behavior |
| Tool Auto-Discovery | ✅ Working | Agents query registry on startup |
| Tool Self-Registration | ✅ Working | Tools register on startup |
| Example Tool (Calculator) | ✅ Working | FastAPI, 4 operations |
| Multi-Agent Communication | 🟡 Partial | Agents can list each other |
| Tool Creation Agent | ❌ Not built | **Phase 2** |
| Neo4j Persistence | ❌ Not built | **Phase 2** |
| Auto-redeploy | ❌ Not built | **Phase 2** |

---

## 🔮 Phase 2: Tools Agent

**Next step:** Build an agent that can CODE new tools!

### **Tools Agent Capabilities:**
1. **Code Generation**
   - Given a task, writes tool code (Python/FastAPI)
   - Generates Dockerfile
   - Writes requirements.txt

2. **Build + Push**
   - Runs `docker build`
   - Pushes to Docker Hub: `meta-foodie/{tool-name}:latest`

3. **Registration**
   - Calls `POST /tools/register` with metadata
   - Meta-controller spawns container
   - Tool becomes available to all agents

### **Example Flow:**
```
User → "I need a web scraper tool"
    ↓
Tools Agent → Generates scraper.py + Dockerfile
           → Builds docker image
           → Pushes to Docker Hub
           → Registers with meta-controller
           → Meta-controller spawns container
    ↓
All agents → Can now use "scraper" tool!
```

---

## 🧩 Architecture Benefits

### **For Development:**
- ✅ Add tools without touching agent code
- ✅ Update tools without restarting agents
- ✅ Test tools in isolation

### **For Scaling:**
- ✅ Run multiple tool instances (horizontal scaling)
- ✅ Load balance via Docker Swarm/K8s
- ✅ Each tool has own resources

### **For Security:**
- ✅ Tool containers are sandboxed
- ✅ Gateway can enforce rate limits
- ✅ Easy to audit tool usage

### **For Maintenance:**
- ✅ Update one tool → doesn't affect others
- ✅ Clear separation of concerns
- ✅ Easy to version and rollback

---

## 📝 Notes

- **In-memory registries:** Simple, fast, perfect for Phase 1. Will add Neo4j in Phase 2.
- **Same agent image:** All 3 agents use identical Docker image, different via `SYSTEM_PROMPT`.
- **Tool isolation:** Each tool = separate container = can't interfere with each other.
- **Gateway pattern:** Meta-controller is single entry point for all tool usage.

---

## 🎓 Key Learnings from Swarms

Applied patterns from `kyegomez/swarms`:
1. ✅ Simple base classes (no over-engineering)
2. ✅ Thread-safe in-memory registries
3. ✅ Boss agent pattern (will use for Tools Agent)
4. ✅ Dynamic agent spawning (achieved via env vars)

---

## 🏁 Conclusion

**Phase 1 is COMPLETE!** 🎉

We have a working unified control plane with:
- Dynamic agent spawning (prompt-agnostic)
- Dynamic tool discovery
- API gateway for tool execution
- Thread-safe service registries
- Tool auto-registration

**Next:** Build the Tools Agent that can code, build, and deploy new tools on the fly!
