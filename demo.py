import os
import sys
import warnings

# Suppress guardrails warnings
warnings.filterwarnings("ignore", message="Could not obtain an event loop.*", category=UserWarning)

# Add src to path so imports work
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.agent.graph import run_brain_agent
from src.agent.deps import BrainDeps
from src.infra.db import DatabaseManager
from src.security.pii import PIIGuard
from src.memory.episodic import EpisodicMemory
from src.infra.observability import setup_observability

def main():
    # Initialize observability (OTLP tracing)
    setup_observability()
    # 1. Setup Dependencies
    # We use a local persistent ChromaDB so your ingested PDFs are saved
    db_manager = DatabaseManager(
        sqlite_path="brain.db", 
        chroma_path="./brain_chroma_db"
    )
    db_manager.connect()
    
    pii_guard = PIIGuard()
    episodic_memory = EpisodicMemory(storage_dir="./agent_memory")
    deps = BrainDeps(db=db_manager, pii=pii_guard, memory=episodic_memory)

    print("🧠 Second Brain Agent Loaded")
    print("Type 'quit' to exit.")
    print("--------------------------------------------------")

    # 2. Interactive Loop
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["quit", "exit"]:
            break
            
        try:
            response = run_brain_agent(user_input, deps)
            print(f"Agent: {response}")
        except ValueError as e:
            # Handle guardrail violations
            print(f"⚠️  Guardrail: {e}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()