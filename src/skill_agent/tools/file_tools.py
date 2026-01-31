from langchain_core.tools import tool
from pathlib import Path

@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file. Overwrites if exists."""
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f"Successfully wrote {len(content)} bytes to {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"

@tool
def read_file(path: str) -> str:
    """Read content from a file."""
    try:
        content = Path(path).read_text()
        return content
    except Exception as e:
        return f"Error reading file: {str(e)}"

@tool
def list_dir(path: str) -> str:
    """List contents of a directory."""
    try:
        p = Path(path)
        if not p.exists():
            return f"Directory {path} does not exist"
        items = [f"{x.name}{'/' if x.is_dir() else ''}" for x in p.iterdir()]
        return "\n".join(items)
    except Exception as e:
        return f"Error listing directory: {str(e)}"
