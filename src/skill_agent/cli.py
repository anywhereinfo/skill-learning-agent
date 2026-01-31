import sys
import cmd
from typing import Optional
from .process_manager import AgentProcessManager

class AgentCLI(cmd.Cmd):
    intro = 'Welcome to the Skill-Learning Agent CLI. Type help or ? to list commands.\nType a task description to spawn an agent.\nType exit() or Ctrl+C to quit.'
    prompt = '(arch) '

    def __init__(self):
        super().__init__()
        self.manager = AgentProcessManager()

    def default(self, line):
        """Handle tasks (default behavior)."""
        if line.strip() == "exit()":
            self.do_exit("")
            return True
            
        task = line
        # Heuristic: Skill learning is always > 5s
        print(f"Estimating work for: '{task}'...")
        print("Estimated time: > 5s. Spawning sub-agent...")
        
        # We need a skill name. For CLI, we can ask or generate one.
        # Simple prompt for now:
        skill_name = input("Enter a name for this skill (slug-style): ").strip()
        if not skill_name:
            print("Aborted: Skill name required.")
            return
            
        pid = self.manager.spawn_agent(task, skill_name)
        if pid:
            print(f"Agent spawned with PID: {pid}")
        else:
            print("Error: Max agents reached. Wait for one to finish.")

    def do_list(self, arg):
        """List running agent processes."""
        procs = self.manager.list_processes()
        if not procs:
            print("No active agents.")
        else:
            print("Active Agents:")
            for pid, name in procs.items():
                print(f"[{pid}] {name}")

    def do_kill(self, arg):
        """Kill a process by ID."""
        pid = arg.strip()
        if self.manager.kill_process(pid):
            print(f"Killed process {pid}")
        else:
            print(f"Process {pid} not found.")

    def do_exit(self, arg):
        """Exit the CLI."""
        print("Exiting...")
        procs = self.manager.list_processes()
        if procs:
            print(f"Warning: {len(procs)} agents are still running.")
            choice = input("Do you want to (k)ill them or (w)ait for them? [k/w]: ").lower()
            if choice == 'w':
                self.manager.shutdown(force=False)
            else:
                self.manager.shutdown(force=True)
        return True

    def do_quit(self, arg):
        return self.do_exit(arg)

def main():
    cli = AgentCLI()
    try:
        cli.cmdloop()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        cli.do_exit("")

if __name__ == '__main__':
    main()
