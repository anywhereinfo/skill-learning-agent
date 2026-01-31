# Skill-Learning Agent: Code Walkthrough

Welcome to the **Skill-Learning Agent (Arch)** codebase! This document is designed to help you understand the system architecture, component interactions, and how to navigate the source code.

## 🗺️ High-Level Architecture

The agent is built using **LangGraph** for state management and orchestration, and **LangChain** for LLM interactions. It follows a **multi-phase execution model**:

1.  **Discovery**: Finds relevant skills for a task.
2.  **Planning**: Decomposes the task into steps.
3.  **Execution**: Executes each step using tools, with a loop for Verification.
4.  **Reflection**: Evaluates the quality of work.
5.  **Packaging**: Converts the implementation into a reusable skill.

### Directory Structure

```
skill-learning-agent/
├── src/skill_agent/
│   ├── cli.py              # 🚀 Entry Point: Interactive REPL
│   ├── process_manager.py  # ⚙️ Process Manager: Spawns sub-agents
│   ├── graph.py            # 🧠 The Brain: LangGraph wiring
│   ├── state.py            # 💾 State Definitions (AgentState, PlanStep)
│   ├── config.py           # 🔧 Configuration Management
│   ├── registry.py         # 📚 Skill Registry: Indexing & Discovery
│   ├── integrations.py     # 🔌 Integration Manager: Credentials & Status
│   ├── memory.py           # 🧠 Memory Systems: Long-term & Short-term
│   ├── nodes/              # 🧩 Graph Nodes (The Agents)
│   │   ├── discovery.py    #    - Finds skills
│   │   ├── activation.py   #    - Prompts for credentials
│   │   ├── planner.py      #    - creates implementation plan
│   │   ├── executor.py     #    - executes code/tools
│   │   ├── reflector.py    #    - critiques and decides next step
│   │   └── packager.py     #    - saves work as new skill
│   ├── tools/              # 🛠️ Tools
│   │   ├── code_tools.py   #    - execute_python, run_tests
│   │   └── file_tools.py   #    - read/write files
│   └── prompts/            # 📝 LLM Prompts
└── skills/                 # 📂 Where learned skills are stored
```

---

## 🚀 Where to Start Reading

### 1. The Entry Points (`cli.py` & `process_manager.py`)
Start here to understand how the agent is launched and managed.
-   **`cli.py`**: A `cmd.Cmd` loop that takes user input. It estimates task duration.
-   **`process_manager.py`**: Uses `multiprocessing` to spawn independent agent processes. It ensures we don't exceed concurrency limits.

### 2. The Brain (`graph.py`)
This is the most critical file. It defines the **StateGraph**.
-   Look at `create_skill_learning_graph()`.
-   Trace the edges: `skill_discovery` -> `planner` -> `executor` -> `reflector`.
-   Notice the conditional edge in `route_reflector`: it determines if we loop back to `executor` (refine/next step) or move to `packager` (success).

### 3. The State (`state.py`)
Understand the data flowing through the graph.
-   **`AgentState`**: The big dictionary holding everything.
-   **`PlanStep`**: Represents a single step in the plan (status, code, instructions).
-   **`Reflection`**: The output of the Reflector node (scores, critiques).

### 4. The Nodes (`nodes/`)
Each file in `nodes/` corresponds to a step in the graph.
-   **`planner.py`**: Good for understanding how the agent "thinks" about a task. Uses `gpt-4o` with structured output (`ImplementationPlan`).
-   **`executor.py`**: The "hands" of the agent. It binds tools (`tools/`) to the LLM and executes them. notice how it handles the "ReAct" loop (currently simplified).
-   **`reflector.py`**: The "quality control". It compares the Planner's acceptance criteria against the Executor's output.

### 5. Registry & Integrations (`registry.py`, `integrations.py`)
-   **`registry.py`**: Scans the `skills/` directory for `SKILL.md` files. This is how the agent "remembers" what it learned.
-   **`integrations.py`**: Manages API keys and "active" status of external tools (like Slack, GitHub).

---

## 🔍 Key Concepts

### Dynamic Skill Loading
The agent doesn't just write code; it *learns*.
-   **Learning**: Happens in `packager.py`. It takes the working code, writes a `SKILL.md`, and saves it to `skills/<new_skill>/`.
-   **Using**: Happens in `discovery.py` & `planner.py`. The Planner sees the `SKILL.md` of existing skills and can instruct the Executor to use them.

### Parallelism
In `state.py`, `PlanStep` has `can_run_in_parallel`.
-   The **Planner** identifies independent steps.
-   *Future Implementation*: The **Executor** will look at this flag to spawn parallel threads/processes for those steps (currently sequential for safety).

### Memory
Implemented in `memory.py`.
-   **Short-term**: Session scope.
-   **Long-term**: Persistent JSON (migrating to Vector Store). Stores "lessons learned" to improve future planning.

## 🛠️ Running the Code

1.  **Install**: `pip install -e .` (or install dependencies)
2.  **Configure**: Copy `.env.example` to `.env` and set `OPENAI_API_KEY`.
3.  **Run**: `python -m skill_agent.cli`
4.  **Task**: Try "Create a Python script that calculates the Fibonacci sequence and saves it to fib.py".

## 🐛 Troubleshooting

-   **Graph Compilation Error**: Check `graph.py` imports and edge definitions.
-   **LLM Errors**: Verify `OPENAI_API_KEY` in `.env`.
-   **Tool Errors**: The agent effectively has `sudo` in the project dir. Ensure it has write permissions.
