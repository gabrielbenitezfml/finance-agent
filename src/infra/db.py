import sqlite3
import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List
from pydantic import TypeAdapter
from pydantic_ai.messages import ModelMessage

class DatabaseManager:
    def __init__(self, sqlite_path: str = "brain.db", chroma_path: str = "./chroma_db"):
        self.sqlite_path = sqlite_path
        self.chroma_path = chroma_path
        self.chroma_client = None
        self.sqlite_conn = None
        self._message_adapter = TypeAdapter(List[ModelMessage])

    def connect(self):
        # Setup ChromaDB (Persistent)
        self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
        
        # Setup SQLite
        self.sqlite_conn = sqlite3.connect(self.sqlite_path, check_same_thread=False)
        self._init_sqlite()

    def _init_sqlite(self):
        cursor = self.sqlite_conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                session_id TEXT PRIMARY KEY,
                messages_json TEXT
            )
        """)
        self.sqlite_conn.commit()

    def save_session(self, session_id: str, messages: List[ModelMessage]):
        """
        Demonstrates using ModelMessagesTypeAdapter for serialization.
        """
        json_data = self._message_adapter.dump_json(messages).decode('utf-8')
        cursor = self.sqlite_conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO chat_sessions (session_id, messages_json)
            VALUES (?, ?)
        """, (session_id, json_data))
        self.sqlite_conn.commit()

    def load_session(self, session_id: str) -> List[ModelMessage]:
        cursor = self.sqlite_conn.cursor()
        cursor.execute("SELECT messages_json FROM chat_sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        if row:
            return self._message_adapter.validate_json(row[0])
        return []

# Global instance can be created here or instantiated in main
db_manager = DatabaseManager()

