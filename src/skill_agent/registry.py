import json
import yaml
from pathlib import Path
from datetime import datetime
from .state import SkillMetadata
from .config import load_config

class SkillRegistryManager:
    """Manages discovery, indexing, and retrieval of skills."""
    
    def __init__(self, skills_dir: str | Path | None = None):
        config = load_config()
        self.skills_dir = Path(skills_dir) if skills_dir else config["skills_dir"]
        self.registry_path = self.skills_dir / "_registry.json"
        self.registry = self._load_or_create_registry()
    
    def _load_or_create_registry(self) -> dict:
        """Load existing registry or create new one."""
        if self.registry_path.exists():
            return json.loads(self.registry_path.read_text())
        return {
            "skills": {},
            "capability_index": {},
            "trigger_index": {}
        }
    
    def scan_and_index(self) -> None:
        """Scan skills directory and update registry."""
        if not self.skills_dir.exists():
            self.skills_dir.mkdir(parents=True, exist_ok=True)
            
        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir() and not skill_dir.name.startswith("_"):
                skill_md = skill_dir / "SKILL.md"
                if skill_md.exists():
                    self._index_skill(skill_dir)
        self._save_registry()
    
    def _index_skill(self, skill_dir: Path) -> None:
        """Parse SKILL.md and add to registry."""
        content = (skill_dir / "SKILL.md").read_text()
        
        # Parse YAML frontmatter
        if content.startswith("---"):
            try:
                _, frontmatter, body = content.split("---", 2)
                metadata = yaml.safe_load(frontmatter)
            except ValueError:
                return # Invalid format
        else:
            return  # Invalid skill
        
        # Extract capabilities from description and body
        capabilities = self._extract_capabilities(metadata.get("description", ""), body)
        triggers = self._extract_triggers(metadata.get("description", ""))
        
        skill_meta: SkillMetadata = {
            "name": metadata.get("name", skill_dir.name),
            "description": metadata.get("description", ""),
            "version": metadata.get("version", "1.0.0"),
            "capabilities": capabilities,
            "triggers": triggers,
            "dependencies": metadata.get("dependencies", []),
            "provides": metadata.get("provides", []),
            "path": str(skill_dir),
            "last_updated": datetime.now().isoformat()
        }
        
        # Add to registry
        self.registry["skills"][skill_meta["name"]] = skill_meta
        
        # Update indexes
        for cap in capabilities:
            if cap not in self.registry["capability_index"]:
                self.registry["capability_index"][cap] = []
            if skill_meta["name"] not in self.registry["capability_index"][cap]:
                self.registry["capability_index"][cap].append(skill_meta["name"])
        
        for trigger in triggers:
            if trigger not in self.registry["trigger_index"]:
                self.registry["trigger_index"][trigger] = []
            if skill_meta["name"] not in self.registry["trigger_index"][trigger]:
                self.registry["trigger_index"][trigger].append(skill_meta["name"])
    
    def find_relevant_skills(self, task_description: str) -> list[SkillMetadata]:
        """Find skills relevant to a task description."""
        relevant = set()
        task_lower = task_description.lower()
        
        # Check trigger words
        for trigger, skill_names in self.registry["trigger_index"].items():
            if trigger.lower() in task_lower:
                relevant.update(skill_names)
        
        # Check capabilities
        for capability, skill_names in self.registry["capability_index"].items():
            if capability.lower() in task_lower:
                relevant.update(skill_names)
        
        # Also check name and description directly (simple fallback)
        for name, meta in self.registry["skills"].items():
            if name in task_lower or meta["description"].lower() in task_lower:
                relevant.add(name)
        
        return [self.registry["skills"][name] for name in relevant]
    
    def get_skill(self, skill_name: str) -> SkillMetadata | None:
        """Get a specific skill by name."""
        return self.registry["skills"].get(skill_name)
    
    def load_skill_content(self, skill_name: str) -> dict:
        """Load full skill content including SKILL.md and resources."""
        skill = self.get_skill(skill_name)
        if not skill:
            raise ValueError(f"Skill not found: {skill_name}")
        
        skill_dir = Path(skill["path"])
        content = {
            "path": str(skill_dir),
            "skill_md": (skill_dir / "SKILL.md").read_text(),
            "scripts": {},
            "references": {},
            "assets": [],
            "prompts": {}
        }
        
        # Load scripts
        scripts_dir = skill_dir / "scripts"
        if scripts_dir.exists():
            for script in scripts_dir.glob("*.py"):
                content["scripts"][script.name] = script.read_text()
        
        # Load references
        refs_dir = skill_dir / "references"
        if refs_dir.exists():
            for ref in refs_dir.glob("*.md"):
                content["references"][ref.name] = ref.read_text()
        
        # List assets (don't load binary files)
        assets_dir = skill_dir / "assets"
        if assets_dir.exists():
            content["assets"] = [str(p.relative_to(skill_dir)) for p in assets_dir.rglob("*") if p.is_file()]
        
        # Load prompts
        prompts_dir = skill_dir / "prompts"
        if prompts_dir.exists():
            for prompt in prompts_dir.glob("*.py"):
                content["prompts"][prompt.name] = prompt.read_text()
        
        return content
    
    def register_new_skill(self, skill_dir: Path) -> None:
        """Register a newly created skill."""
        self._index_skill(skill_dir)
        self._save_registry()
    
    def _save_registry(self) -> None:
        """Save registry to disk."""
        self.registry_path.write_text(json.dumps(self.registry, indent=2))
    
    def _extract_capabilities(self, description: str, body: str) -> list[str]:
        """Extract capability keywords from skill content."""
        # Use simple keyword matching for now
        keywords = [
            "send message", "create channel", "authentication", "api call",
            "file processing", "data transformation", "webhook", "event handling",
            "oauth", "rest api", "graphql", "database", "caching", "email",
            "report", "notification"
        ]
        found = []
        text = (description + " " + body).lower()
        for kw in keywords:
            if kw in text:
                found.append(kw)
        return found
    
    def _extract_triggers(self, description: str) -> list[str]:
        """Extract trigger words from description."""
        words = description.lower().split()
        stop_words = {"the", "a", "an", "is", "are", "for", "to", "with", "and", "or"}
        # Just take significant words for now
        return [w for w in words if w not in stop_words and len(w) > 3][:10]
