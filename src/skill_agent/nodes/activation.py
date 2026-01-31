from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from ..state import AgentState
from ..config import load_config
from ..prompts.activation_prompts import ACTIVATION_SYSTEM_PROMPT, ACTIVATION_USER_PROMPT

def activation_prompt_node(state: AgentState) -> dict:
    """
    Generates a prompt for the user to activate missing integrations.
    """
    config = load_config()
    missing = state.get("pending_activation", [])
    
    if not missing:
        # Should not happen if routed here correctly, but handle gracefully
        return {"phase": "planning"}
        
    formatted_missing = []
    for m in missing:
        formatted_missing.append(f"- {m['display_name']} ({m['description']})")
        for cred in m['credentials']:
            formatted_missing.append(f"  - Env Var: {cred['env_var']} ({cred['type']})")
    
    formatted_list = "\n".join(formatted_missing)
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, google_api_key=config["google_api_key"])
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", ACTIVATION_SYSTEM_PROMPT),
        ("user", ACTIVATION_USER_PROMPT)
    ])
    
    chain = prompt | llm
    
    response = chain.invoke({
        "missing_integrations": formatted_list,
        "task_description": state.get("task_description", ""),
        "formatted_missing_list": formatted_list
    })
    
    return {
        "user_prompt": response.content,
        "awaiting_user_input": True,
        "phase": "awaiting_activation"
    }
