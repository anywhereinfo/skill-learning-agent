import os
from pathlib import Path
from typing import TypedDict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class AgentConfig(TypedDict):
    """Global agent configuration."""
    project_root: Path
    skills_dir: Path
    brain_dir: Path
    google_api_key: str | None
    langsmith_api_key: str | None
    verbose: bool

def load_config() -> AgentConfig:
    """Load configuration from environment and defaults."""
    project_root = Path(os.getcwd())
    
    # Default skills directory is "./skills" relative to cwd
    skills_dir = project_root / "skills"
    skills_dir.mkdir(exist_ok=True)
    
    # Brain directory for agent state/memory
    brain_dir = project_root / ".skill-agent"
    brain_dir.mkdir(exist_ok=True)
    
    return {
        "project_root": project_root,
        "skills_dir": skills_dir,
        "brain_dir": brain_dir,
        "google_api_key": os.getenv("GOOGLE_API_KEY"),
        "langsmith_api_key": os.getenv("LANGSMITH_API_KEY"),
        "verbose": os.getenv("VERBOSE", "false").lower() == "true"
    }
