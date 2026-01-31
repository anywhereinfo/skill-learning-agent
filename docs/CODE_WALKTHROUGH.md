# Skill-Learning Agent: Code Walkthrough (Atlas 2.2.0)

Welcome to the **Atlas** codebase! Previously known as "Arch", this system has evolved into a high-performance agent that learns and executes specialized skills.

## 🗺️ High-Level Architecture

Atlas uses **LangGraph** for structured state orchestration and **Gemini 2.5 (Pro/Flash)** for planning and execution. It follows a **Reflective Execution Model**:

1.  **Discovery**: Scans the skill registry for matching capabilities.
2.  **Activation**: Proactively checks for required credentials/integrations.
3.  **Planning**: Decomposes tasks using `gemini-2.5-flash` for high-speed plan generation.
4.  **Execution**: Executes steps using a ReAct agent with **First-Class Skill Tools**.
5.  **Reflection**: A high-precision `gemini-2.5-pro` node evaluates work against criteria.
6.  **Refinement**: Surgically loops back to the executor with specific feedback if needed.
7.  **Packaging**: Persists successful implementations as reusable skills.

### Directory Structure

```
skill-learning-agent/
├── src/skill_agent/
│   ├── cli.py              # 🚀 Entry Point: Interactive REPL
│   ├── graph.py            # 🧠 The Brain: LangGraph wiring (w/ Supabase persistence)
│   ├── state.py            # 💾 State Definitions (AgentState, ProgressReport)
│   ├── nodes/              # 🧩 Atlas Nodes (The Brain Layers)
│   │   ├── planner.py      #    - High-speed flash planning
│   │   ├── executor.py     #    - Dynamic @tool loading & ReAct execution
│   │   ├── reflector.py    #    - High-fidelity critical evaluation
│   │   └── memory.py       #    - Short-term pruning & context management
│   ├── tools/              # 🛠️ Core Tools (File, Code, Pytest)
│   └── registry.py         # 📚 Skill Registry: Dynamic discovery
├── skills/                 # 📂 Learned skills (e.g., web-research, slack-bot)
└── .env                    # 🔧 Config (SUPABASE_URI, GOOGLE_API_KEY)
```

---

## 🚀 Key Evolutionary Features

### 1. First-Class Skill Tools (v2.1.7+)
Atlas no longer just "writes code" to use a skill. It **dynamically imports** skill scripts (decorated with `@tool`) as native tools. This makes research and communication flows faster and more reliable.

### 2. Flash Planning & Pro Reflection
We split the brain:
-   **Planner**: Uses `gemini-2.5-flash` to generate implementation plans in seconds.
-   **Reflector**: Uses `gemini-2.5-pro` to provide "senior engineer" level critique.

### 3. Context-Aware Refinement (v2.2.0)
Atlas features "Surgical History Pruning". When the Reflector asks for a minor fix (e.g., "Add citations"), Atlas **preserves** its previous work in history, allowing it to build upon the existing summary rather than starting from scratch.

### 4. Supabase Persistence
The graph is no longer purely ephemeral. It utilizes a `PostgresSaver` backed by Supabase to track long-running jobs, enabling pauses for human feedback (HITL).

---

## 🛠️ Running Atlas

1.  **Configure**: Set `GOOGLE_API_KEY` and `SUPABASE_URI` in `.env`.
2.  **Launch**: `python -m skill_agent.cli`
3.  **Monitor**: Watch real-time timing logs (e.g., `Agent executor completed in 12.4s`) and tool calls in your terminal.

## 🐛 Debugging Tips

-   **Stuck?**: Look for `DEBUG: Invoking...` logs. Large synthesis steps may take ~10-15s without tool output.
-   **Skill Loading**: Check `DEBUG: Registered skill tool...` to ensure your `@tool` decorated scripts are being picked up.
-   **Sequencing**: Atlas strictly validates role alternation (`User` -> `Assistant`). Any sequence error will trigger a `ValueError` immediately for easy debugging.
