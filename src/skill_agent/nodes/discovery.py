from ..state import AgentState
from ..registry import SkillRegistryManager

def skill_discovery_node(state: AgentState) -> dict:
    """
    Scans for available skills and identifies those relevant to the current task.
    """
    registry = SkillRegistryManager()
    
    # Ensure registry is up to date
    registry.scan_and_index()
    
    # Find skills relevant to the task
    task_description = state.get("task_description", "")
    relevant_skills = registry.find_relevant_skills(task_description)
    
    # Always include skills explicitly requested if any (logic could be added here)
    
    return {
        "available_skills": relevant_skills,
        # We don't decide skills_to_use here yet; the planner does that.
        # But we provide the menu of options.
    }
