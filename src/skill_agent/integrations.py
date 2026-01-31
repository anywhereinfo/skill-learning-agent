import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from .state import IntegrationConfig, CredentialRequirement, IntegrationStatus
from .config import load_config

class IntegrationRegistryManager:
    """Manages integration activation, credentials, and status."""
    
    def __init__(self, brain_dir: str | Path | None = None):
        config = load_config()
        self.brain_dir = Path(brain_dir) if brain_dir else config["brain_dir"]
        self.registry_path = self.brain_dir / "integrations.json"
        self.registry = self._load_or_create_registry()
    
    def _load_or_create_registry(self) -> Dict[str, Any]:
        if self.registry_path.exists():
            return json.loads(self.registry_path.read_text())
        return {
            "integrations": {},
            "active_integrations": []
        }
    
    def register_integration_from_skill(self, skill_name: str, skill_path: str) -> None:
        """
        Analyze a skill and register it as an available integration if it's not already there.
        This would typically involve parsing the SKILL.md to find required env vars.
        For now, we'll assume a simpler registration or that SKILL.md parsing happens here.
        """
        # In a real impl, we'd re-parse SKILL.md. 
        # For prototype, we check if it's already known or infer from env vars if possible.
        pass

    def get_integration(self, integration_id: str) -> IntegrationConfig | None:
        return self.registry["integrations"].get(integration_id)

    def list_integrations(self) -> list[IntegrationConfig]:
        return list(self.registry["integrations"].values())

    def get_active_integrations(self) -> list[IntegrationConfig]:
        """Return list of correctly configured and active integrations."""
        active = []
        for int_id in self.registry["active_integrations"]:
            config = self.get_integration(int_id)
            if config:
                # Re-verify credentials on fetch
                if self.check_credentials(config):
                    active.append(config)
        return active
    
    def check_credentials(self, config: IntegrationConfig) -> bool:
        """Check if all required credentials are set in environment."""
        all_set = True
        for cred in config["credentials"]:
            is_set = bool(os.getenv(cred["env_var"]))
            cred["is_set"] = is_set
            if not is_set and cred["required"]:
                all_set = False
        return all_set

    def activate_integration(self, integration_id: str) -> bool:
        """Mark integration as active if credentials are valid."""
        config = self.get_integration(integration_id)
        if not config:
            return False
            
        if self.check_credentials(config):
            config["status"] = IntegrationStatus.ACTIVE
            config["activated_at"] = datetime.now().isoformat()
            config["error_message"] = None
            if integration_id not in self.registry["active_integrations"]:
                self.registry["active_integrations"].append(integration_id)
            self._save_registry()
            return True
        else:
            config["status"] = IntegrationStatus.PENDING
            self._save_registry()
            return False

    def deactivate_integration(self, integration_id: str) -> None:
        """Deactivate an integration."""
        if integration_id in self.registry["active_integrations"]:
            self.registry["active_integrations"].remove(integration_id)
        
        config = self.get_integration(integration_id)
        if config:
            config["status"] = IntegrationStatus.DISABLED
        
        self._save_registry()

    def _save_registry(self) -> None:
        self.registry_path.write_text(json.dumps(self.registry, indent=2))
        
    def scan_for_integrations(self, skills_registry_data: Dict) -> None:
        """
        Scans available skills for potential integrations.
        Updates internal registry with found integrations.
        """
        # This implementation expects the skills registry data to be passed in,
        # or we could initialize SkillRegistryManager here. 
        # For simplicity, we'll assume we parse 'skills' from the data.
        pass 
