import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage

from ..state import AgentState, Artifact, ProgressReport
from ..config import load_config
from ..prompts.executor_prompts import EXECUTOR_SYSTEM_PROMPT, EXECUTOR_USER_PROMPT
from ..tools.file_tools import write_file, read_file, list_dir
from ..tools.code_tools import execute_python_code, run_pytest

def executor_node(state: AgentState) -> dict:
    """Execute the current plan step."""
    config = load_config()
    
    current_step_idx = state["current_step_index"]
    plan = state["implementation_plan"]
    
    if current_step_idx >= len(plan):
        return {"phase": "reflecting"} # Done with all steps
        
    current_step = plan[current_step_idx]
    
    # Setup Tools
    tools = [write_file, read_file, list_dir, execute_python_code, run_pytest]
    
    # Initialize Agent with Tools
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, google_api_key=config["google_api_key"])
    llm_with_tools = llm.bind_tools(tools)
    
    # Prepare Prompt
    active_integrations_str = ", ".join([i["display_name"] for i in state.get("active_integrations", [])])
    
    user_msg_content = EXECUTOR_USER_PROMPT.format(
        step_title=current_step["title"],
        step_description=current_step["description"],
        acceptance_criteria="\n".join([f"- {c}" for c in current_step["acceptance_criteria"]]),
        project_root=str(config["project_root"]),
        active_integrations=active_integrations_str or "None"
    )
    
    messages = [
        SystemMessage(content=EXECUTOR_SYSTEM_PROMPT),
        HumanMessage(content=user_msg_content)
    ]
    
    # Simple ReAct Loop (could be replaced by `create_react_agent` from langgraph.prebuilt, 
    # but manually implementing gives us more control over artifacts/state updates if needed)
    # For now, we'll let the LangGraph node be the simple invoker, but ideally this node 
    # would be a sub-graph or a loop. 
    # To keep it simple for this phase: We will rely on a single turn or a fixed loop.
    # A standard "agent" loop is better here.
    
    # Let's simple-invoke for now, but in reality this needs a loop to handle tool calls.
    # Since we are implementing the *node*, and this node is part of a graph, 
    # we might want to just make THIS node the entry to a sub-graph or handle the loop.
    # Given the requirements, I'll implement a basic loop here.
    
    from langgraph.prebuilt import create_react_agent
    
    # Create valid LangChain tools list
    lc_tools = [write_file, read_file, list_dir, execute_python_code, run_pytest]
    
    agent_executor = create_react_agent(llm, lc_tools)
    
    # Invoke the agent
    result = agent_executor.invoke({
        "messages": messages
    })
    
    # Extract output
    final_message = result["messages"][-1].content
    
    # Update Plan Step Status
    # In a real scenario, we'd check if it actually succeeded.
    # For now, assume success if no error was thrown.
    current_step["status"] = "completed"
    
    # Create Progress Report
    report: ProgressReport = {
        "step_id": current_step["step_id"],
        "timestamp": "iso-now", # TODO
        "status": "completed",
        "summary": f"Executed step: {current_step['title']}",
        "details": str(final_message),
        "blockers": [],
        "next_actions": []
    }
    
    # In a full impl, we'd parse `final_message` or tool outputs to find artifacts.
    # Here we assume tool side effects (writing files) are the artifacts.
    
    return {
        "implementation_plan": plan, # Updated status
        "current_step_index": current_step_idx + 1, # Move to next step
        "progress_reports": [report],
        # If we have more steps, stay in executing. If done, go to reflecting?
        # Actually logic usually is: Execute Step -> Reflect on Step -> Next Step or Refine.
        # So we go to 'reflecting' after EACH step.
        "phase": "reflecting" 
    }
