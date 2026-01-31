import multiprocessing
import time
import uuid
import signal
import sys
from typing import Dict, Any, Optional

class AgentProcessManager:
    """
    Manages background agent processes.
    Enforces concurrency limits and handles graceful shutdown.
    """
    
    def __init__(self, max_concurrent: int = 10):
        self.max_concurrent = max_concurrent
        self.active_processes: Dict[str, multiprocessing.Process] = {}
        self.results: Dict[str, Any] = {} # Shared dict ideally, or queue
        # For simple prototype, we just track process handles.
        
    def spawn_agent(self, task_description: str, skill_name: str) -> Optional[str]:
        """
        Spawn a new agent process for a task.
        Returns process_id if successful, None if at capacity.
        """
        self._cleanup_finished()
        
        if len(self.active_processes) >= self.max_concurrent:
            return None
            
        process_id = str(uuid.uuid4())[:8]
        p = multiprocessing.Process(
            target=self._run_agent_task,
            args=(process_id, task_description, skill_name),
            name=f"Agent-{process_id}"
        )
        p.start()
        self.active_processes[process_id] = p
        return process_id
        
    def _run_agent_task(self, process_id: str, task: str, skill: str):
        """Wrapper to run the agent graph in a separate process."""
        try:
            from .graph import create_skill_learning_graph
            
            # Re-initialize graph in new process
            graph = create_skill_learning_graph()
            
            initial_state = {
                "task_description": task,
                "skill_name": skill,
                "current_step_index": 0,
                "phase": "discovering",
                "messages": []
            } # Type: AgentState
            
            print(f"[{process_id}] Starting task: {task}...")
            
            # Run the graph
            # This is blocking for this process
            config = {"configurable": {"thread_id": process_id}}
            result = graph.invoke(initial_state, config=config)
            
            print(f"[{process_id}] Task complete.")
            
        except Exception as e:
            print(f"[{process_id}] Error: {str(e)}")
            
    def _cleanup_finished(self):
        """Remove finished processes from tracking."""
        finished = []
        for pid, p in self.active_processes.items():
            if not p.is_alive():
                finished.append(pid)
        for pid in finished:
            del self.active_processes[pid]
            
    def list_processes(self) -> Dict[str, str]:
        """List active processes."""
        self._cleanup_finished()
        return {pid: p.name for pid, p in self.active_processes.items()}
        
    def kill_process(self, process_id: str) -> bool:
        """Kill a specific process."""
        if process_id in self.active_processes:
            self.active_processes[process_id].terminate()
            del self.active_processes[process_id]
            return True
        return False
        
    def shutdown(self, force: bool = False):
        """Shutdown all processes."""
        self._cleanup_finished()
        if not self.active_processes:
            return
            
        if not force:
            print(f"Waiting for {len(self.active_processes)} processes to finish...")
            for p in self.active_processes.values():
                p.join()
        else:
            print(f"Terminating {len(self.active_processes)} processes...")
            for p in self.active_processes.values():
                p.terminate()
