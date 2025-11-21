from typing import List, Dict, Any
from pydantic import BaseModel, Field
from pydantic_ai.messages import ModelMessage

class Document(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ChatSession(BaseModel):
    session_id: str
    messages: List[ModelMessage] = Field(default_factory=list)

