# General Purpose Agent Runtime

## Objective

Build a domain-agnostic agent system capable of:
- Understanding complex prompts
- Decomposing tasks
- Executing code in multiple runtimes
- Producing artifacts (code, reports, visuals)

---

## Core Architecture

User Prompt
→ Planner Agent
→ Task Graph
→ Executor Agents
→ Tool Registry
→ Sandbox Execution
→ Artifact Storage
→ Feedback Loop

---

## Components

### 1. LLM Manager
- Handles multiple models
- Supports streaming and retries

---

### 2. Prompt Manager
- Builds structured prompts
- Injects:
  - skills
  - context
  - memory

---

### 3. Skill Manager

Domain packs generator:
an engine that generates markdown file to generate the domain pack

Each pack contains:
- rules.md
- examples.md
- tools.md
- mathematical derivation is needed
- algorithms/numerical algorithms to carry out the task
- a list of all thing along with line nos. in the skill pack 

---

### 4. Planner Agent
- Converts prompt into task graph

---

### 5. Executor Agent
- Executes tasks using tools

---

### 6. Tool Registry

Supported tools:
- Python execution
- Node execution
- Shell execution
- Browser automation
- File system operations
- External APIs

---

### 7. Sandbox Manager

Features:
- isolated environment per session
- supports Python + Node
- persistent filesystem
- use AIO system (https://github.com/agent-infra/sandbox)

---

### 8. Memory System

Short-term:
- current reasoning

Long-term:
- user history

Semantic:
- embeddings

---

### 9. Agent Loop

Loop:
1. Plan
2. Execute
3. Observe
4. Refine

---

### 10. Artifact Manager

Stores outputs:
- code files
- PDFs
- images
- data files

---

### 11. Queue Manager
- async execution
- retries

---

### 12. Event Bus

Emits:
- task lifecycle events
- tool usage events
- errors

---

### 13. Observability

Tracks:
- logs
- execution traces
- LLM usage

---

## Data Flow

Frontend → API → Orchestrator → Planner → Executor → Sandbox → Artifact Store → Frontend

---

## Design Principles

- Modular
- Domain-agnostic
- Tool-driven execution
- Safe sandboxing
- Iterative refinement

---

## Future Extensions

- Multi-agent collaboration
- Autonomous long-running agents
- Self-improving skills
- Cross-domain reasoning