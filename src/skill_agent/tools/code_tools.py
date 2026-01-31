import subprocess
import sys
from langchain_core.tools import tool
from typing import Dict, Any

@tool
def execute_python_code(code: str) -> str:
    """
    Execute a snippet of Python code.
    The code runs in the current environment but in a separate process.
    Output (stdout/stderr) is captured and returned.
    """
    try:
        # Wrap code to ensure proper execution
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=30  # Timeout to prevent infinite loops
        )
        output = result.stdout
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        return output
    except subprocess.TimeoutExpired:
        return "Error: Execution timed out (30s limit)"
    except Exception as e:
        return f"Error executing code: {str(e)}"

@tool
def run_pytest(test_path: str) -> str:
    """Run pytest on a specific file or directory."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", test_path],
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else "")
    except Exception as e:
        return f"Error running tests: {str(e)}"
