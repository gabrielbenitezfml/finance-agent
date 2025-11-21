from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseSettings):
    logfire_token: str = ""
    otlp_endpoint: str = "http://localhost:4318/v1/traces"
    
    # Model configuration - defaults to OpenAI, can be overridden via env var
    model: str = "anthropic:claude-sonnet-4-5"
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY")
    openai_api_key: str = ""
    
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')

settings = Settings()

