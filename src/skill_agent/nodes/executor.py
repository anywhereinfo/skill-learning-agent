import os
import sys
import importlib.util
from datetime import datetime
from pathlib import Path
from typing import Any
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.prebuilt import create_react_agent
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from ..state import AgentState, Artifact, ProgressReport
from ..config import load_config
from ..prompts.executor_prompts import EXECUTOR_SYSTEM_PROMPT, EXECUTOR_USER_PROMPT
from ..tools.file_tools import write_file, read_file, list_dir
from ..tools.code_tools import execute_python_code, run_pytest
from ..utils import verify_message_sequence
from ..registry import SkillRegistryManager

def executor_node(state: AgentState) -> dict:
    """
    Execute the current plan step using a ReAct agent.
    Supports scratch memory, strict context ordering, and HITL pauses.
    """
    print("DEBUG: executor_node entered", flush=True)
    config = load_config()
    
    current_step_idx = state["current_step_index"]
    plan = state["implementation_plan"]
    
    # 0. Safety Check
    if current_step_idx >= len(plan):
        print("DEBUG: All steps completed. Moving to reflecting phase.", flush=True)
        return {"phase": "reflecting"}
        
    current_step = plan[current_step_idx]
    print(f"DEBUG: Executor starting step {current_step_idx}: '{current_step['title']}'...", flush=True)
    
    # 1. Initialize LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", 
        temperature=0.4, 
        google_api_key=config["google_api_key"]
    )
    all_tools = [write_file, read_file, list_dir, execute_python_code, run_pytest]
    
    # 2. Construct Prompt & Context
    active_integrations_str = ", ".join([i["display_name"] for i in state.get("active_integrations", [])])
    
    user_msg_content = EXECUTOR_USER_PROMPT.format(
        step_title=current_step["title"],
        step_description=current_step["description"],
        acceptance_criteria="\n".join([f"- {c}" for c in current_step["acceptance_criteria"]]),
        project_root=str(config["project_root"]),
        active_integrations=active_integrations_str or "None"
    )
    
    if current_step.get("skill_instructions"):
        user_msg_content += f"\n\nSkill Usage Instructions:\n{current_step['skill_instructions']}"
    
    existing_messages = state.get("messages", [])
    reflections = state.get("reflections", [])
    scratch_memory = state.get("scratch_memory", [])
    
    # A. Filter existing messages to remove any misplaced SystemMessages
    # and ensure we don't end on a hanging tool call (already done in step 3, but let's be safe)
    clean_history = [m for m in existing_messages if not isinstance(m, SystemMessage)]
    
    # B. Build the new turn messages (Human only)
    # Order: 1. Feedback, 2. Previous Achievements, 3. The Task Instructions
    final_human_parts = []
    
    # 1. Feedback from Reflector
    is_retry = False
    if reflections:
        last_ref = reflections[-1]
        if last_ref.get("decision") == "refine" and last_ref.get("step_id") == current_step["step_id"]:
            is_retry = True
            feedback_msg = f"### FEEDBACK FROM PREVIOUS ATTEMPT:\n{last_ref.get('refinement_instructions')}"
            final_human_parts.append(feedback_msg)
            print("DEBUG: Including reflector feedback in prompt.", flush=True)

    # 2. Scratch Context (Previous Achievements)
    if scratch_memory:
        scratch_str = "\n".join([f"- {item}" for item in scratch_memory])
        final_human_parts.append(f"### PREVIOUS ACHIEVEMENTS (from context):\n{scratch_str}")

    # 3. The Task Instructions (Goal)
    final_human_parts.append(user_msg_content)

    new_human_msg = HumanMessage(content="\n\n".join(final_human_parts))

    # 3. Handle history filtering
    # If it's a 'refine' decision, we WANT to keep the attempt so the agent can fix it.
    # We only prune if it's a retry after a CRITICAL FAILURE (like a NameError or infinite loop)
    # or if the history is getting too large (which memory_node handles).
    if is_retry:
        # Check if the last decision was a 'refine' (means work was done, just needs fixing)
        # vs a 'failure' (not yet explicitly modeled as a separate decision, but we can look at the feedback)
        feedback_content = reflections[-1].get("refinement_instructions", "").lower()
        is_critical_failure = "error" in feedback_content or "fail" in feedback_content or "exception" in feedback_content
        
        if is_critical_failure:
            print("DEBUG: Critical failure detected in previous attempt. Pruning history to prevent loops.", flush=True)
            filtered_messages = []
            for m in clean_history:
                m_content = getattr(m, 'content', "")
                if f"Current Step: {current_step['title']}" in m_content:
                    break # Prune here
                filtered_messages.append(m)
            
            # Ensure we didn't leave a trailing AIMessage with tool_calls
            while filtered_messages:
                last_m = filtered_messages[-1]
                if isinstance(last_m, AIMessage) and last_m.tool_calls:
                    filtered_messages.pop()
                    continue
                break
            clean_history = filtered_messages
        else:
            print("DEBUG: Refine decision (not failure). Keeping previous attempt context.", flush=True)
    
    # C. Construct FINAL message list: [SystemMessage, ...clean_history, new_human_msg]
    # Ensure role alternation: If clean_history ends with HumanMessage, merge new_human_msg into it.
    if clean_history and isinstance(clean_history[-1], HumanMessage):
        last_human = clean_history.pop()
        combined_content = f"{last_human.content}\n\n--- FOLLOW-UP INSTRUCTIONS ---\n{new_human_msg.content}"
        new_human_msg = HumanMessage(content=combined_content)
        print("DEBUG: Merged new instruction into trailing HumanMessage for alternation.", flush=True)

    all_messages = [SystemMessage(content=EXECUTOR_SYSTEM_PROMPT)] + clean_history + [new_human_msg]
    
    # 3.5 Verify Context Compliance
    verify_message_sequence(all_messages, node_name="executor_node")
    
    # 3.7 Load Tools (Core + Skills)
    registry = SkillRegistryManager()
    
    # Load tools from requested skills (uniquely)
    loaded_skills = set()
    for skill_name in current_step.get("uses_skills", []):
        if skill_name in loaded_skills:
            continue
        loaded_skills.add(skill_name)
        
        skill = registry.get_skill(skill_name)
        if skill:
            skill_path = Path(skill["path"])
            scripts_dir = skill_path / "scripts"
            
            # 1. Add to PYTHONPATH so internal imports work
            current_env_path = os.environ.get("PYTHONPATH", "")
            if str(skill_path) not in current_env_path:
                os.environ["PYTHONPATH"] = f"{skill_path}:{current_env_path}"
                print(f"DEBUG: Added skill '{skill_name}' to path for execution.", flush=True)

            # 2. Dynamically load tools (@tool decorated functions)
            if scripts_dir.exists():
                for script_path in scripts_dir.glob("*.py"):
                    try:
                        module_name = f"skill_tools_{skill_name}_{script_path.stem}"
                        spec = importlib.util.spec_from_file_location(module_name, str(script_path))
                        module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(module)
                        
                        # Find objects that look like tools (have 'name' and 'invoke' or are decorated)
                        for attr_name in dir(module):
                            obj = getattr(module, attr_name)
                            # Check if it's a LangChain tool (BaseTool instance)
                            if hasattr(obj, "name") and hasattr(obj, "description") and hasattr(obj, "args_schema"):
                                if obj not in all_tools:
                                    all_tools.append(obj)
                                    print(f"DEBUG: Registered skill tool '{obj.name}' from {script_path.name}", flush=True)
                    except Exception as e:
                        print(f"DEBUG: Failed to dynamically load tools from {script_path}: {e}", flush=True)

    # 3.8 Setup Callbacks for visibility
    class ToolLogHandler(BaseCallbackHandler):
        def on_tool_start(self, serialized, input_str, **kwargs):
            print(f"-- Tool Call: {serialized.get('name')} | Input: {input_str[:100]}...", flush=True)
        def on_tool_end(self, output, **kwargs):
            print(f"-- Tool Result: {str(output)[:100]}...", flush=True)

    # 4. Invoke Agent
    import time
    start_time = time.time()
    print(f"DEBUG: Invoking agent executor for step '{current_step['title']}'...", flush=True)
    try:
        # Re-create agent with current tools/config if needed, but for now we use the global one
        # or we should really create it here to be dynamic.
        dynamic_agent = create_react_agent(llm, all_tools) 
        result = dynamic_agent.invoke(
            {"messages": all_messages},
            config={"callbacks": [ToolLogHandler()]}
        )
        duration = time.time() - start_time
        print(f"DEBUG: Agent executor completed in {duration:.2f}s.", flush=True)
    except Exception as e:
        print(f"DEBUG: FATAL ERROR in agent executor after {time.time() - start_time:.2f}s: {str(e)}", flush=True)
        raise e
    
    # 5. Extract New Messages & Check for HITL
    # Since state.messages is now a pure list (replacement), we want to return the FULL history
    # for the checkpointer to save. 
    full_history = result["messages"]
    new_messages_only = result["messages"][len(all_messages):]
    
    awaiting_input = False
    waiting_reason = None
    
    for m in new_messages_only:
        m_content = getattr(m, 'content', "") or ""
        # Look for the HITL marker [[HITL_REQUIRED: raison]]
        if "[[HITL_REQUIRED]]" in m_content:
            awaiting_input = True
            import re
            match = re.search(r"\[\[HITL_REQUIRED:\s*(.*?)\]\]", m_content)
            waiting_reason = match.group(1) if match else "User input/validation required."
            break
            
    # 6. Final State Update
    current_status = "awaiting_user_input" if awaiting_input else "completed"
    current_step["status"] = current_status
    
    report: ProgressReport = {
        "step_id": current_step["step_id"],
        "timestamp": datetime.now().isoformat(),
        "status": current_status,
        "summary": f"{'[PAUSED] ' if awaiting_input else ''}Step: {current_step['title']}",
        "details": f"Reason: {waiting_reason}" if awaiting_input else "Step completed successfully.",
        "blockers": [waiting_reason] if awaiting_input else [],
        "next_actions": ["Wait for user input"] if awaiting_input else ["Proceed to next step / reflection"]
    }
    
    return {
        "implementation_plan": plan,
        "current_step_index": current_step_idx if awaiting_input else current_step_idx + 1,
        "progress_reports": [report],
        "messages": full_history,  # REPLACES state["messages"]
        "awaiting_user_input": awaiting_input,
        "waiting_reason": waiting_reason,
        "phase": "reflecting" if not awaiting_input else "awaiting_user_input"
    }
