from __future__ import annotations
import warnings
from pydantic_ai import Agent
from src.agent.deps import BrainDeps
from src.agent.tools import list_pdfs, ingest_pdf, retrieval_tool, get_stock_price, get_market_news, get_conversation_history
from src.config import settings
from src.security.topic_guardrail import validate_finance_query
from opentelemetry import trace

# Suppress guardrails warnings
warnings.filterwarnings("ignore", message="Could not obtain an event loop.*", category=UserWarning)

tracer = trace.get_tracer(__name__)

BASE_SYSTEM_PROMPT = """
You are a "Second Brain" assistant designed to help the user manage and retrieve information from their financial PDF documents and get real-time stock market data.

Your capabilities include:
1. Listing available PDF documents in the data directory.
2. Ingesting specific PDF documents into your memory (vector store).
3. Retrieving information from your memory to answer questions about financial documents.
4. Getting real-time stock prices for any ticker symbol (e.g., AAPL, MSFT, GOOGL, META).
5. Retrieving market news articles, optionally filtered by stock symbols.
6. Accessing conversation history to recall past interactions.

When asked to "remember" or "ingest" a document, first list the documents to see what's available if you don't know the exact name, then ingest it.
When asked questions about the financials from PDFs, always try to retrieve relevant information first.
When asked about stock prices, use the get_stock_price tool with the appropriate ticker symbol.
When asked about market news, use the get_market_news tool.

You have episodic memory - you remember past conversations and can reference them to provide contextually relevant responses.

Answer the user's query clearly and concisely based on the retrieved information or stock data.
"""

def get_system_prompt(memory_context: str = "") -> str:
    """Generate system prompt with memory context."""
    if memory_context:
        return f"""{BASE_SYSTEM_PROMPT}

### Previous Conversation Context:
{memory_context}

Use this context to provide more personalized and contextually relevant responses. Reference past conversations when relevant.
"""
    return BASE_SYSTEM_PROMPT

# Agent will be created dynamically with memory context
def create_agent(memory_context: str = "") -> Agent:
    """Create agent with memory context."""
    return Agent(
        settings.model,
        deps_type=BrainDeps,
        system_prompt=get_system_prompt(memory_context),
        tools=[list_pdfs, ingest_pdf, retrieval_tool, get_stock_price, get_market_news, get_conversation_history]
    )

def run_brain_agent(query: str, deps: BrainDeps) -> str:
    """
    Entry point to run the agent synchronously.
    Injects BrainDeps into the agent execution.
    
    Raises:
        ValueError: If the query is not finance-related (guardrail check)
    """
    with tracer.start_as_current_span("run_brain_agent") as span:
        span.set_attribute("query", query)
        
        # Validate query is finance-related before processing
        with tracer.start_as_current_span("validate_finance_query"):
            validate_finance_query(query)
        
        # Get memory context from episodic memory
        memory_context = deps.memory.get_conversation_context(query)
        
        # Create agent with memory context
        agent = create_agent(memory_context)
        
        # Run agent
        with tracer.start_as_current_span("agent_execution"):
            result = agent.run_sync(query, deps=deps)
            span.set_attribute("response_length", len(result.output))
        
        # Store conversation in episodic memory
        deps.memory.add_conversation(query, result.output)
        
        return result.output

async def run_brain_agent_async(query: str, deps: BrainDeps) -> str:
    """
    Entry point to run the agent asynchronously.
    Injects BrainDeps into the agent execution.
    
    Raises:
        ValueError: If the query is not finance-related (guardrail check)
    """
    with tracer.start_as_current_span("run_brain_agent_async") as span:
        span.set_attribute("query", query)
        
        # Validate query is finance-related before processing
        with tracer.start_as_current_span("validate_finance_query"):
            validate_finance_query(query)
        
        # Get memory context from episodic memory
        memory_context = deps.memory.get_conversation_context(query)
        
        # Create agent with memory context
        agent = create_agent(memory_context)
        
        # Run agent
        with tracer.start_as_current_span("agent_execution"):
            result = await agent.run(query, deps=deps)
            span.set_attribute("response_length", len(result.output))
        
        # Store conversation in episodic memory
        deps.memory.add_conversation(query, result.output)
        
        return result.output
