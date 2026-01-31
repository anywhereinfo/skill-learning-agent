# Atlas Skill Interface (v2.2.0)

Skills in Atlas are now **First-Class Tools**. They are dynamically imported by the executor and must follow these rules to be recognized:

## 🛠️ Implementation Rules

1.  **Decorator**: Every function intended to be used as a tool MUST be decorated with `@tool` from `langchain_core.tools`.
2.  **Type Hints**: You must provide clear type hints for all arguments.
3.  **Docstrings**: A descriptive docstring is REQUIRED. This is what the LLM uses to decide when to call the tool.

## example: `web_search.py`

```python
from langchain_core.tools import tool
from typing import List

@tool
def search_web(query: str, max_results: int = 5) -> List[str]:
    """
    Search google and return a list of URLs.
    
    Args:
        query: The search string.
        max_results: Max number of links to return.
    """
    # implementation here...
```

## 📂 Location
Place your scripts in `skills/<skill-name>/scripts/`. Atlas will automatically scan this directory and register any `@tool` decorated functions as native capabilities.
