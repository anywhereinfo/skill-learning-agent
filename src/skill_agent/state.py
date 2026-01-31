import operator
from typing import TypedDict, Literal, Annotated, Any
from langgraph.graph.message import add_messages

class PlanStep(TypedDict):
    """A single step in the implementation plan."""
    step_id: str
    title: str
    description: str
    acceptance_criteria: list[str]
    estimated_complexity: Literal["low", "medium", "high"]
    dependencies: list[str]
    status: Literal["pending", "in_progress", "completed", "failed", "refined", "blocked"]
    
    # Skill Usage
    uses_skills: list[str]              # Skills to load and use for this step
    skill_instructions: str | None      # How to use the skills
    
    # Parallelism
    can_run_in_parallel: bool           # If true, can run concurrently with other independent steps

class Reflection(TypedDict):
    """Reflection on a completed step or artifact."""
    step_id: str
    observations: list[str]
    issues_identified: list[str]
    improvements_suggested: list[str]
    confidence_score: float  # 0.0 to 1.0
    decision: Literal["proceed", "refine", "rollback"]
    refinement_instructions: str | None
    needs_additional_skills: bool
    fundamental_approach_wrong: bool

class Artifact(TypedDict):
    """An artifact produced during execution."""
    artifact_id: str
    artifact_type: Literal["code", "config", "documentation", "test", "template", "prompt", "task", "other"]
    file_path: str
    content: str
    step_id: str
    version: int

class ProgressReport(TypedDict):
    """Progress report for a step or phase."""
    step_id: str
    timestamp: str
    status: str
    summary: str
    details: str
    blockers: list[str]
    next_actions: list[str]

class SkillMetadata(TypedDict):
    """Metadata for a registered skill."""
    name: str
    description: str
    version: str
    capabilities: list[str]
    triggers: list[str]
    dependencies: list[str]
    provides: list[str]
    path: str
    last_updated: str

class CredentialRequirement(TypedDict):
    """Requirement for an integration credential."""
    name: str
    description: str
    type: Literal["api_key", "oauth2", "username_password", "webhook_url", "other"]
    required: bool
    env_var: str
    is_set: bool

class IntegrationStatus(str):
    AVAILABLE = "available"
    PENDING = "pending"
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"

class IntegrationConfig(TypedDict):
    """Configuration for an integration."""
    integration_id: str
    skill_name: str
    display_name: str
    description: str
    status: str  # IntegrationStatus
    credentials: list[CredentialRequirement]
    config_values: dict
    activated_at: str | None
    last_verified_at: str | None
    error_message: str | None

class AgentState(TypedDict):
    """The central state of the skill learning agent."""
    
    # Input
    task_description: str
    skill_name: str
    
    # Skill Discovery
    available_skills: list[SkillMetadata]
    skills_to_use: list[str]
    loaded_skill_content: dict[str, dict]
    
    # Integration Awareness
    active_integrations: list[IntegrationConfig]
    required_integrations: list[str]
    pending_activation: list[IntegrationConfig]
    
    # Planning
    implementation_plan: list[PlanStep]
    current_step_index: int
    
    # Execution
    artifacts: Annotated[list[Artifact], operator.add]
    execution_context: dict
    
    # Reflection & Refinement
    reflections: Annotated[list[Reflection], operator.add]
    refinement_count: int
    max_refinements: int
    
    # Reporting
    progress_reports: Annotated[list[ProgressReport], operator.add]
    
    # Conversation
    messages: Annotated[list, add_messages]
    
    # Skill Package Output
    skill_package: dict | None
    
    # User Interaction
    awaiting_user_input: bool
    user_prompt: str | None
    
    # Control Flow
    phase: Literal[
        "discovering", 
        "planning", 
        "executing", 
        "reflecting", 
        "packaging", 
        "awaiting_activation", 
        "complete", 
        "failed"
    ]
