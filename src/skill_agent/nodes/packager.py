import shutil
from pathlib import Path
from typing import List
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from ..state import AgentState
from ..config import load_config
from ..registry import SkillRegistryManager
from ..prompts.packager_prompts import PACKAGER_SYSTEM_PROMPT, PACKAGER_USER_PROMPT

class SkillFileMove(BaseModel):
    source_path: str
    destination_path: str

class SkillPackageModel(BaseModel):
    skill_name: str
    files: List[SkillFileMove]
    skill_md: str
    dependencies: List[str]

def packager_node(state: AgentState) -> dict:
    """Package artifacts into a reusable skill."""
    config = load_config()
    registry = SkillRegistryManager(config["skills_dir"])
    
    # Summarize progress
    progress_summary = "\n".join([
        f"- Step {r['step_id']}: {r['status']} - {r['summary']}" 
        for r in state.get("progress_reports", [])
    ])
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.2, google_api_key=config["google_api_key"])
    structured_llm = llm.with_structured_output(SkillPackageModel)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PACKAGER_SYSTEM_PROMPT),
        ("user", PACKAGER_USER_PROMPT)
    ])
    
    result = structured_llm.invoke({
        "task_description": state["task_description"],
        "skill_name": state["skill_name"],
        "progress_summary": progress_summary,
        "dependencies_used": ", ".join(state.get("skills_to_use", []))
    })
    
    # Perform Packaging
    skill_dir = config["skills_dir"] / result.skill_name
    skill_dir.mkdir(parents=True, exist_ok=True)
    
    # Write SKILL.md
    (skill_dir / "SKILL.md").write_text(result.skill_md)
    
    # Move/Copy Files
    project_root = config["project_root"]
    for file_move in result.files:
        src = project_root / file_move.source_path
        dst = skill_dir / file_move.destination_path
        
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Copy instead of move for safety during dev
            shutil.copy2(src, dst)
            
    # Register the new skill
    registry.register_new_skill(skill_dir)
    
    return {
        "skill_package": result.model_dump(),
        "phase": "complete"
    }
