import json
from pathlib import Path
from typing import List, Dict, Any
from .config import load_config

class MemoryManager:
    """
    Manages short-term (session) and long-term (persistent) memory.
    """
    
    def __init__(self, brain_dir: str | Path | None = None):
        config = load_config()
        self.brain_dir = Path(brain_dir) if brain_dir else config["brain_dir"]
        self.long_term_path = self.brain_dir / "long_term_memory.json"
        self._ensure_memory_store()
        
        # Short-term memory is ephemeral for the session
        self.short_term: Dict[str, Any] = {}

    def _ensure_memory_store(self) -> None:
        if not self.long_term_path.exists():
            self.long_term_path.write_text(json.dumps([], indent=2))

    def add_short_term(self, key: str, value: Any) -> None:
        """Store ephemeral data for the current session."""
        self.short_term[key] = value

    def get_short_term(self, key: str, default: Any = None) -> Any:
        return self.short_term.get(key, default)

    def add_long_term(self, content: str, metadata: Dict[str, Any]) -> None:
        """
        Store persistent memory.
        TODO: detailed implementation with Vector Store (e.g. Supabase pgvector).
        For now, we append to a JSON list.
        """
        memories = self._load_long_term()
        memories.append({
            "content": content,
            "metadata": metadata,
            "timestamp": "iso-timestamp-here" # TODO: real timestamp
        })
        self._save_long_term(memories)

    def search_long_term(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieve relevant memories.
        TODO: meaningful semantic search.
        For now, simple keyword match.
        """
        memories = self._load_long_term()
        query_lower = query.lower()
        results = []
        
        for mem in memories:
            if query_lower in mem["content"].lower():
                results.append(mem)
                
        return results[:limit]

    def _load_long_term(self) -> List[Dict[str, Any]]:
        return json.loads(self.long_term_path.read_text())

    def _save_long_term(self, memories: List[Dict[str, Any]]) -> None:
        self.long_term_path.write_text(json.dumps(memories, indent=2))
