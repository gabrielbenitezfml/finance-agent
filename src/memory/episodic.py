"""
Episodic memory system for storing and retrieving conversation history.
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional


class EpisodicMemory:
    """Episodic memory system for storing conversation history."""
    
    def __init__(self, storage_dir: str = "./agent_memory"):
        """Initialize the episodic memory system with a storage directory."""
        # Create storage directory
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)
        
        # Episodic memory file
        self.conversations_file = os.path.join(
            storage_dir, "conversations_episodic.json"
        )
        
        # Initialize conversations store
        self.conversations = self._load_json(self.conversations_file, default=[])
    
    def _load_json(self, file_path: str, default: Any = None) -> Any:
        """Load data from a JSON file or return default if file doesn't exist."""
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return default
        return default
    
    def _save_json(self, data: Any, file_path: str) -> None:
        """Save data to a JSON file."""
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def add_conversation(
        self,
        user_message: str,
        agent_response: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a conversation turn to episodic memory."""
        conversation = {
            "user_message": user_message,
            "agent_response": agent_response,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
        }
        
        self.conversations.append(conversation)
        self._save_json(self.conversations, self.conversations_file)
    
    def search_conversations(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for past conversations using keyword matching."""
        query_terms = query.lower().split()
        results = []
        
        for conv in self.conversations:
            # Search in both user message and agent response
            text = f"{conv['user_message']} {conv['agent_response']}".lower()
            
            # Score based on number of matching terms
            score = sum(1 for term in query_terms if term in text)
            
            if score > 0:
                results.append((conv, score))
        
        # Sort by score (descending) and return top matches
        results.sort(key=lambda x: x[1], reverse=True)
        return [item[0] for item in results[:limit]]
    
    def get_recent_conversations(self, count: int = 5) -> List[Dict[str, Any]]:
        """Get the most recent conversations."""
        return (
            self.conversations[-count:]
            if len(self.conversations) >= count
            else self.conversations
        )
    
    def get_conversation_context(self, current_message: str, max_recent: int = 3) -> str:
        """Generate conversation context for the LLM."""
        if not self.conversations:
            return ""
        
        # Get recent conversations
        recent = self.get_recent_conversations(count=max_recent)
        
        # Also search for relevant past conversations
        relevant = self.search_conversations(current_message, limit=2)
        
        # Combine and deduplicate
        all_convs = {}
        for conv in recent + relevant:
            # Use timestamp as key to avoid duplicates
            key = conv.get("timestamp", "")
            if key not in all_convs:
                all_convs[key] = conv
        
        # Sort by timestamp (most recent first)
        sorted_convs = sorted(
            all_convs.values(),
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )[:max_recent]
        
        if not sorted_convs:
            return ""
        
        # Format conversations
        context_parts = []
        for conv in sorted_convs:
            context_parts.append(
                f"User: {conv['user_message']}\nAgent: {conv['agent_response']}"
            )
        
        return "\n\n".join(context_parts)
    
    def clear_memory(self) -> None:
        """Clear all conversation history."""
        self.conversations = []
        self._save_json(self.conversations, self.conversations_file)

