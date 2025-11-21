# Second Brain - Financial Document Assistant

A personal "Second Brain" AI agent system designed to help you manage and query information from company financial PDF documents. Built with `pydantic-ai`, this agent acts as your intelligent financial document assistant, capable of ingesting PDFs, retrieving relevant information, and answering questions about financial data.

## Overview

This project implements an AI agent that:
- **Ingests** financial PDF documents from a local directory
- **Chunks** documents intelligently for efficient retrieval
- **Stores** document embeddings in a vector database (ChromaDB)
- **Retrieves** relevant information using semantic search
- **Answers** questions about financial data using RAG (Retrieval-Augmented Generation)
- **Gets real-time stock prices** for any ticker symbol using Yahoo Finance
- **Retrieves market news** articles filtered by stock symbols
- **Guards** against non-finance queries using topic classification

## Architecture

### Core Components

- **Agent Framework**: `pydantic-ai` - Type-safe AI agent orchestration
- **Vector Store**: `chromadb` - Persistent vector database for document embeddings
- **PDF Processing**: `pypdf` - Text extraction from PDF files
- **Stock Data**: `yfinance` - Real-time stock prices and market news
- **Topic Guardrails**: `guardrails-ai` - Validates queries are finance-related
- **Persistence**: `sqlite3` - Chat session storage
- **Security**: `gliner` - PII detection and redaction
- **Observability**: `logfire`, `opentelemetry` - Tracing and monitoring
- **Evaluation**: `pydantic-evals` - Structured evaluation framework

### How It Works

```
┌─────────────────┐
│  User Query     │
│  "What is Meta's│
│   revenue?"     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Topic Guardrail │  ← Validates query is finance-related
│  (guardrails)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  pydantic-ai    │
│     Agent       │
└────────┬────────┘
         │
         ├─→ Retrieval Tool → ChromaDB → Relevant Chunks
         │
         ▼
┌─────────────────┐
│  LLM Response   │  ← Answers using retrieved context
└─────────────────┘
```

## Features

### 1. **Intelligent PDF Ingestion**
- Automatically extracts text from PDF files
- Chunks documents into ~4000 character segments with 200 character overlap
- Stores chunks with metadata (source file, chunk index) in ChromaDB
- Handles large documents efficiently

### 2. **Semantic Retrieval**
- Uses vector similarity search to find relevant document chunks
- Retrieves top 5 most relevant chunks per query
- Limits total context to ~150k characters to stay within token limits
- Returns context-aware answers based on ingested documents

### 3. **Topic Guardrails**
- Validates all queries are finance-related using `guardrails-ai`
- Allows operational commands (list PDFs, ingest documents)
- Blocks non-finance queries with helpful error messages
- Custom validator checks for finance keywords

### 4. **Operational Commands**
- `list PDFs` - View available documents in the data directory
- `ingest [filename].pdf` - Add a PDF to the knowledge base
- Natural language queries about financial data

## Setup

### Prerequisites

- Python 3.10+
- `uv` package manager (recommended) or `pip`
- Docker and Docker Compose (for observability/tracing)

### Installation

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Create virtual environment and install dependencies**:
   ```bash
   uv venv
   uv pip install -e .
   ```

3. **Set up environment variables**:
   Create a `.env` file in the project root:
   ```bash
   # Required: Set your LLM API key
   OPENAI_API_KEY=your-openai-key-here
   # OR
   ANTHROPIC_API_KEY=your-anthropic-key-here
   
   # Optional: Configure model
   MODEL=openai:gpt-4o-mini  # or anthropic:claude-sonnet-4-5
   
   # Optional: Observability (for tracing)
   OTLP_ENDPOINT=http://localhost:4318/v1/traces
   LOGFIRE_TOKEN=your-logfire-token  # Optional: for Logfire cloud
   ```

4. **Create data directory**:
   ```bash
   mkdir -p data
   ```
   Place your financial PDF files in the `data/` directory.

### Observability Setup (Optional but Recommended)

To view traces and monitor agent performance:

1. **Start the OTLP collector and Jaeger UI**:
   ```bash
   docker-compose up -d
   ```

2. **Verify services are running**:
   ```bash
   docker-compose ps
   ```

3. **Access Jaeger UI**:
   Open your browser to: http://localhost:16686
   
   You'll see:
   - **Service**: `second-brain-agent`
   - **Traces**: All agent executions with spans for:
     - Query validation (guardrail)
     - Agent execution
     - Tool calls (retrieval, ingestion, etc.)
     - LLM calls

4. **View traces**:
   - Select `second-brain-agent` from the service dropdown
   - Click "Find Traces"
   - Click on any trace to see detailed span information

5. **Stop services** (when done):
   ```bash
   docker-compose down
   ```

**What you'll see in traces**:
- Query text and response length
- Guardrail validation spans
- Tool execution times (PDF ingestion, retrieval)
- LLM call latency and token usage
- Error traces if something fails

## Usage

### Interactive Demo

Run the interactive demo to chat with your Second Brain:

```bash
uv run python demo.py
```

**Example interactions**:
```
You: List my PDFs
Agent: Available PDFs: Mader_group_annual.pdf, Meta_2024_Q4.pdf, Google_annual_report.pdf

You: Ingest Mader_group_annual.pdf
Agent: PDF Mader_group_annual.pdf ingested successfully as 127 chunks.

You: What is Mader's revenue?
Agent: Based on the financial documents, Mader Group reported revenue of $872 million...

You: What is Meta's revenue in 2024?
Agent: According to Meta's 2024 financial statements, the company reported revenue of $164.5 billion...

You: What is Apple's stock price?
Agent: Stock: Apple Inc. (AAPL)
Current Price: $175.43
Previous Close: $174.79
Volume: 45,234,567 shares
Market Cap: $2.75T

You: Get market news for Meta and Google
Agent: Market News (10 articles):
1. Meta Announces New AI Features...
   Source: TechCrunch
   Date: 2024-11-21 10:30:00
   Link: https://...
```

### Programmatic Usage

```python
from src.agent.graph import run_brain_agent
from src.agent.deps import BrainDeps
from src.infra.db import DatabaseManager
from src.security.pii import PIIGuard

# Setup dependencies
db_manager = DatabaseManager(
    sqlite_path="brain.db",
    chroma_path="./brain_chroma_db"
)
db_manager.connect()

pii_guard = PIIGuard()
deps = BrainDeps(db=db_manager, pii=pii_guard)

# Query the agent
response = run_brain_agent("What is Google's revenue?", deps)
print(response)
```

### Evaluation Suite

Run the evaluation suite to test the agent's performance:

```bash
uv run python src/evals/main_eval.py
```

The evaluation suite includes test cases for:
- Revenue queries for specific companies (Mader, Google, Meta)
- Retrieval accuracy
- Response quality using LLM judges

## Project Structure

```
capstone/
├── src/
│   ├── agent/
│   │   ├── graph.py          # Main agent definition and entry points
│   │   ├── tools.py          # PDF ingestion, retrieval, and listing tools
│   │   └── deps.py           # Dependency injection (DB, PII guard)
│   ├── security/
│   │   ├── topic_guardrail.py  # Finance topic validation using guardrails
│   │   └── pii.py            # PII detection and redaction
│   ├── infra/
│   │   ├── db.py             # Database manager (ChromaDB, SQLite)
│   │   └── observability.py  # Logfire/OpenTelemetry setup
│   ├── models/
│   │   └── domain.py         # Domain models
│   ├── config.py             # Configuration and settings
│   └── evals/
│       └── main_eval.py      # Evaluation suite
├── data/                      # Place PDF files here
├── demo.py                    # Interactive demo script
├── pyproject.toml            # Project dependencies
└── README.md                 # This file
```

## How the Agent Works

### 1. **Document Ingestion Flow**

When you ask to ingest a PDF:
1. Agent calls `ingest_pdf` tool
2. Tool extracts text from PDF using `pypdf`
3. Text is chunked into ~4000 character segments with overlap
4. Each chunk is embedded and stored in ChromaDB with metadata
5. Agent confirms successful ingestion

### 2. **Query Processing Flow**

When you ask a question:
1. **Guardrail Check**: Query is validated to ensure it's finance-related
2. **Tool Selection**: Agent decides which tools to use (usually `retrieval_tool`)
3. **Retrieval**: Relevant document chunks are retrieved from ChromaDB
4. **Context Assembly**: Top chunks are assembled into context
5. **LLM Generation**: Agent generates answer using retrieved context
6. **Response**: Final answer is returned to user

### 3. **Chunking Strategy**

Documents are chunked to:
- **Size**: ~4000 characters per chunk (~1000 tokens)
- **Overlap**: 200 characters between chunks for context continuity
- **Benefits**: 
  - Efficient retrieval (smaller, focused chunks)
  - Better relevance (chunks match query intent)
  - Token limit compliance (avoids exceeding model limits)

### 4. **Stock Price Tools**

When you ask about stock prices:
1. Agent calls `get_stock_price` tool with the ticker symbol
2. Tool fetches real-time data from Yahoo Finance using `yfinance`
3. Returns formatted information: current price, previous close, volume, market cap
4. Agent presents the information clearly

For market news:
1. Agent calls `get_market_news` tool
2. Can filter by specific stock symbols or get general market news
3. Returns formatted list of articles with headlines, sources, dates, and links

### 5. **Guardrail Mechanism**

The topic guardrail:
- Uses `guardrails-ai` with custom `FinanceTopicValidator`
- Checks for finance-related keywords (including stock-related terms)
- Allows operational commands (list, ingest, etc.)
- Raises `ValueError` with helpful message if query is off-topic

## Configuration

### Model Selection

Configure the model in `.env` or `src/config.py`:

```python
# Default: openai:gpt-4o-mini
MODEL=openai:gpt-4o-mini

# Or use Anthropic Claude
MODEL=anthropic:claude-sonnet-4-5
```

### Chunking Parameters

Adjust chunking in `src/agent/tools.py`:

```python
CHUNK_SIZE = 4000      # Characters per chunk
CHUNK_OVERLAP = 200    # Overlap between chunks
```

### Retrieval Settings

Modify retrieval in `src/agent/tools.py`:

```python
n_results=5           # Number of chunks to retrieve
MAX_CHARS = 150000    # Maximum total context size
```

## Evaluation

The project includes a comprehensive evaluation suite that tests:
- **Revenue Queries**: Tests accuracy for specific company revenue questions
- **Retrieval Quality**: Verifies relevant information is retrieved
- **Response Quality**: Uses LLM judges to evaluate answer accuracy

Run evaluations:
```bash
uv run python src/evals/main_eval.py
```

## Observability

The project includes comprehensive observability using OpenTelemetry for tracing agent operations.

### Setup OTLP Collector and Jaeger

1. **Start the OTLP collector and Jaeger UI**:
   ```bash
   docker-compose up -d
   ```

2. **Access Jaeger UI**:
   Open your browser to: http://localhost:16686

3. **View traces**:
   - Select `second-brain-agent` from the service dropdown
   - Click "Find Traces"
   - Click on any trace to see detailed span information

### What's Traced

All agent operations are automatically instrumented:
- **Query processing**: Full request/response cycle with query text and response length
- **Guardrail validation**: Topic classification checks
- **Tool execution**: PDF ingestion, retrieval operations with timing
- **LLM calls**: Model interactions with latency and token usage (via pydantic-ai instrumentation)

### Trace Structure

```
run_brain_agent
├── validate_finance_query (guardrail check)
└── agent_execution
    ├── retrieval_tool (if used)
    ├── ingest_pdf (if used)
    ├── get_stock_price (if used)
    ├── get_market_news (if used)
    └── LLM call spans (from pydantic-ai instrumentation)
```

### Configuration

The OTLP endpoint is configured in `.env`:
```bash
OTLP_ENDPOINT=http://localhost:4318/v1/traces
```

**Optional**: If you have a Logfire account, set `LOGFIRE_TOKEN` in your `.env` to send traces to Logfire cloud in addition to local Jaeger.

### Stop Services

When done viewing traces:
```bash
docker-compose down
```

## Limitations

- **PDF Quality**: Text extraction quality depends on PDF structure
- **Token Limits**: Large documents are chunked, which may lose some context
- **Finance Focus**: Agent is restricted to finance-related queries only
- **Local Storage**: Documents must be in the `data/` directory
- **Observability**: Requires Docker for local trace viewing (Jaeger)

## Future Enhancements

- Web scraping for automatic PDF download
- Multi-modal support (tables, charts)
- Advanced chunking strategies (semantic chunking)
- Conversation memory across sessions
- Export/import knowledge base functionality

## License

[Add your license here]

## Contributing

[Add contribution guidelines if applicable]
