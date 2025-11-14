"""
Simple Agent Registry (inspired by Swarms)
Thread-safe, in-memory, simple!
"""
from threading import Lock
from typing import Dict, List, Optional
from datetime import datetime
import uuid


class AgentRegistry:
    """
    Thread-safe agent registry (inspired by kyegomez/swarms)
    
    Keeps it SIMPLE:
    - In-memory dict (not database for now)
    - Thread-safe with Lock
    - Easy query methods
    """
    
    def __init__(self):
        self.agents: Dict[str, dict] = {}
        self.lock = Lock()
        
    def register(self, agent_id: str, agent_data: dict) -> None:
        """Register an agent (thread-safe)"""
        with self.lock:
            self.agents[agent_id] = {
                **agent_data,
                "registered_at": datetime.utcnow().isoformat(),
                "status": "running"
            }
            print(f"✅ Registered agent: {agent_id}")
    
    def unregister(self, agent_id: str) -> None:
        """Remove an agent"""
        with self.lock:
            if agent_id in self.agents:
                del self.agents[agent_id]
                print(f"🗑️  Unregistered agent: {agent_id}")
    
    def get(self, agent_id: str) -> Optional[dict]:
        """Get agent by ID"""
        with self.lock:
            return self.agents.get(agent_id)
    
    def list_all(self) -> List[dict]:
        """List all agents"""
        with self.lock:
            return [
                {"id": aid, **data} 
                for aid, data in self.agents.items()
            ]
    
    def find_by_type(self, agent_type: str) -> List[dict]:
        """Find agents by type"""
        with self.lock:
            return [
                {"id": aid, **data}
                for aid, data in self.agents.items()
                if data.get("type") == agent_type
            ]
    
    def update_status(self, agent_id: str, status: str) -> None:
        """Update agent status"""
        with self.lock:
            if agent_id in self.agents:
                self.agents[agent_id]["status"] = status
                self.agents[agent_id]["updated_at"] = datetime.utcnow().isoformat()
    
    def query(self, condition: callable) -> List[dict]:
        """Query agents with custom condition (like Swarms!)"""
        with self.lock:
            return [
                {"id": aid, **data}
                for aid, data in self.agents.items()
                if condition(data)
            ]
