from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from ..state import AgentState, PlanStep
from ..config import load_config
from ..prompts.planner_prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT

class PlanStepModel(BaseModel):
    step_id: str
    title: str
    description: str
    acceptance_criteria: List[str]
    estimated_complexity: Literal["low", "medium", "high"]
    dependencies: List[str] = Field(default_factory=list)
    uses_skills: List[str] = Field(default_factory=list)
    skill_instructions: Optional[str] = None
    can_run_in_parallel: bool = False

class ImplementationPlan(BaseModel):
    steps: List[PlanStepModel]
    skills_to_use: List[str]

def format_available_skills(skills: list) -> str:
    if not skills:
        return "None"
    return "\n".join([f"- {s['name']}: {s['description']}" for s in skills])

def planner_node(state: AgentState) -> dict:
    """Generate implementation plan from task description."""
    config = load_config()
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", temperature=0.2, google_api_key=config["google_api_key"])
    structured_llm = llm.with_structured_output(ImplementationPlan)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PLANNER_SYSTEM_PROMPT),
        ("user", PLANNER_USER_PROMPT)
    ])
    
    available_skills_summary = format_available_skills(state.get("available_skills", []))
    
    result = structured_llm.invoke({
        "task_description": state["task_description"],
        "skill_name": state["skill_name"],
        "available_skills_summary": available_skills_summary
    })
    
    # Convert Pydantic models to TypedDicts for state
    plan_steps = []
    for step in result.steps:
        plan_step: PlanStep = {
            "step_id": step.step_id,
            "title": step.title,
            "description": step.description,
            "acceptance_criteria": step.acceptance_criteria,
            "estimated_complexity": step.estimated_complexity,
            "dependencies": step.dependencies,
            "status": "pending",
            "uses_skills": step.uses_skills,
            "skill_instructions": step.skill_instructions,
            "can_run_in_parallel": step.can_run_in_parallel
        }
        plan_steps.append(plan_step)
            
    return {
        "implementation_plan": plan_steps,
        "skills_to_use": result.skills_to_use,
        "current_step_index": 0,
        "phase": "executing",
        "progress_reports": [] 
    }
