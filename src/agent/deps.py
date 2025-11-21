from dataclasses import dataclass
from src.infra.db import DatabaseManager
from src.security.pii import PIIGuard
from src.memory.episodic import EpisodicMemory

@dataclass
class BrainDeps:
    db: DatabaseManager
    pii: PIIGuard
    memory: EpisodicMemory

