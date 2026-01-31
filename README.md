# Skill-Learning Agent (Arch)

**Arch** is an autonomous agent that learns new skills through implementation and reflection.

## 📖 Documentation

- **[Code Walkthrough](docs/CODE_WALKTHROUGH.md)**: Start here! A comprehensive guide to the architecture, components, and how to read the code.

## 🚀 Getting Started

1.  **Install**:
    ```bash
    pip install langchain langgraph langsmith langchain-openai pydantic pyyaml python-dotenv
    ```
2.  **Configure**:
    Copy `.env.example` to `.env` and set your `OPENAI_API_KEY`.
3.  **Run**:
    ```bash
    python -m skill_agent.cli
    ```

## 🧠 Core Features

-   **Skill Learning**: Implements task -> Refine -> Package as reusable skill.
-   **Memory**: Short-term and Long-term persistence.
-   **Integrations**: Manages credentials for external tools.
-   **Parallelism**: Plans independent steps for concurrent execution.
