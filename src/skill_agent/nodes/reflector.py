from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from ..state import AgentState, Reflection
from ..config import load_config
from ..prompts.reflector_prompts import REFLECTOR_SYSTEM_PROMPT, REFLECTOR_USER_PROMPT

class ReflectionModel(BaseModel):
    observations: List[str]
    issues_identified: List[str]
    improvements_suggested: List[str]
    confidence_score: float = Field(ge=0.0, le=1.0)
    decision: Literal["proceed", "refine", "rollback"]
    refinement_instructions: Optional[str] = None

def reflector_node(state: AgentState) -> dict:
    """Evaluate execution and decide on next steps."""
    config = load_config()
    
    current_step_idx = state.get("current_step_index", 0)
    # The current step index was incremented by executor? 
    # Usually executed step is index-1 if executor incremented it. 
    # Let's assume executor increments it AFTER reflection or we manage it carefully.
    # In executor_node implementation: "current_step_index": current_step_idx + 1
    # So the step we just did is at index-1.
    
    executed_step_idx = current_step_idx - 1
    if executed_step_idx < 0:
        return {"phase": "planning"} # Fallback
        
    plan = state["implementation_plan"]
    executed_step = plan[executed_step_idx]
    
    # Get relevant progress report
    # Assuming the last report corresponds to this step
    reports = state.get("progress_reports", [])
    if reports:
        last_report = reports[-1]
        execution_summary = last_report["details"]
    else:
        execution_summary = "No details provided."
        
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", temperature=0.1, google_api_key=config["google_api_key"])
    structured_llm = llm.with_structured_output(ReflectionModel)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", REFLECTOR_SYSTEM_PROMPT),
        ("user", REFLECTOR_USER_PROMPT)
    ])
    
    # Simple artifacts summary (just listing what we have for now, or check file system)
    artifacts_summary = "See file system changes."
    
    result = structured_llm.invoke({
        "step_title": executed_step["title"],
        "acceptance_criteria": "\n".join(executed_step["acceptance_criteria"]),
        "execution_summary": execution_summary,
        "artifacts_summary": artifacts_summary
    })
    
    reflection: Reflection = {
        "step_id": executed_step["step_id"],
        "observations": result.observations,
        "issues_identified": result.issues_identified,
        "improvements_suggested": result.improvements_suggested,
        "confidence_score": result.confidence_score,
        "decision": result.decision,
        "refinement_instructions": result.refinement_instructions,
        "needs_additional_skills": False,
        "fundamental_approach_wrong": False
    }
    
    # Logic for handling decision
    updates = {
        "reflections": [reflection],
        "phase": "executing" # Default next phase
    }
    
    if result.decision == "refine":
        # Decrement step index to retry
        updates["current_step_index"] = executed_step_idx
        plan[executed_step_idx]["status"] = "in_progress"
        # Increment refinement count
        updates["refinement_count"] = state.get("refinement_count", 0) + 1
    elif result.decision == "proceed":
        # Confirmation of success
        plan[executed_step_idx]["status"] = "completed"
        # Reset refinement count for next step
        updates["refinement_count"] = 0
        
        # Check if we are done with all steps
        if current_step_idx >= len(plan):
            updates["phase"] = "packaging"
    
    updates["implementation_plan"] = plan
        
    return updates
