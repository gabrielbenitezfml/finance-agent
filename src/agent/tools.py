import os
from typing import List, Optional
from pydantic_ai import RunContext
from src.agent.deps import BrainDeps
from pypdf import PdfReader
import yfinance as yf
from datetime import datetime

# Chunk size in characters (approximately 1000 tokens per chunk)
CHUNK_SIZE = 4000
CHUNK_OVERLAP = 200

def extract_text_from_pdf(file_path: str) -> str:
    """Extracts text from a PDF file."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Splits text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        # Try to break at a sentence boundary if not at the end
        if end < len(text):
            # Look for sentence endings
            last_period = chunk.rfind('.')
            last_newline = chunk.rfind('\n')
            break_point = max(last_period, last_newline)
            if break_point > chunk_size * 0.5:  # Only break if we're past halfway
                chunk = chunk[:break_point + 1]
                end = start + break_point + 1
        
        chunks.append(chunk.strip())
        start = end - overlap  # Overlap for context
    
    return chunks

def list_pdfs(ctx: RunContext[BrainDeps]) -> List[str]:
    """Lists all PDF files in the data directory."""
    data_dir = "data"
    if not os.path.exists(data_dir):
        # In a real scenario we might want to log this or create it
        os.makedirs(data_dir, exist_ok=True)
        return []
    
    return [f for f in os.listdir(data_dir) if f.lower().endswith('.pdf')]

def ingest_pdf(ctx: RunContext[BrainDeps], file_name: str) -> str:
    """Ingests a PDF file from the data directory into the vector store, chunking it into smaller pieces."""
    data_dir = "data"
    file_path = os.path.join(data_dir, file_name)
    
    if not os.path.exists(file_path):
        return f"File {file_name} not found in {data_dir}."
        
    content = extract_text_from_pdf(file_path)
    if content.startswith("Error reading PDF"):
        return content
    
    # Chunk the content
    chunks = chunk_text(content)
    
    collection = ctx.deps.db.chroma_client.get_or_create_collection(name="brain_docs")
    
    # Ingest each chunk with a unique ID
    ids = []
    documents = []
    metadatas = []
    
    for i, chunk in enumerate(chunks):
        chunk_id = f"{file_name}_chunk_{i}"
        ids.append(chunk_id)
        documents.append(chunk)
        metadatas.append({
            "source": file_name,
            "type": "pdf",
            "chunk_index": i,
            "total_chunks": len(chunks)
        })
    
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    return f"PDF {file_name} ingested successfully as {len(chunks)} chunks."

def retrieval_tool(ctx: RunContext[BrainDeps], query: str) -> str:
    """Retrieves relevant document chunks from the vector store, limiting total size."""
    collection = ctx.deps.db.chroma_client.get_or_create_collection(name="brain_docs")
    
    # Reduce number of results to avoid token limit
    results = collection.query(
        query_texts=[query],
        n_results=5  # Get top 5 most relevant chunks
    )
    
    docs = results.get('documents', [])
    if not docs or not docs[0]:
        return "No relevant documents found."
    
    # Limit total text size to approximately 50k tokens (roughly 200k chars)
    # This is conservative to stay well under the 200k token limit
    MAX_CHARS = 150000
    combined_text = ""
    
    for doc in docs[0]:
        if len(combined_text) + len(doc) > MAX_CHARS:
            # Truncate if adding this doc would exceed limit
            remaining = MAX_CHARS - len(combined_text)
            if remaining > 1000:  # Only add if meaningful amount remains
                combined_text += "\n\n" + doc[:remaining] + "\n[...truncated...]"
            break
        combined_text += "\n\n" + doc
    
    return combined_text.strip()

def get_stock_price(ctx: RunContext[BrainDeps], symbol: str) -> str:
    """
    Get the latest stock price for a given symbol.
    
    Args:
        symbol: Stock ticker symbol (e.g., "AAPL", "MSFT", "GOOGL", "META", "GOOGL")
    
    Returns:
        Latest stock price information including current price, previous close, volume, and market cap
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info
        
        current_price = info.get("currentPrice") or info.get("regularMarketPrice", "N/A")
        previous_close = info.get("previousClose", "N/A")
        volume = info.get("volume", "N/A")
        market_cap = info.get("marketCap", "N/A")
        company_name = info.get("longName") or info.get("shortName", symbol.upper())
        
        # Format market cap if available
        if isinstance(market_cap, (int, float)):
            if market_cap >= 1e12:
                market_cap_str = f"${market_cap/1e12:.2f}T"
            elif market_cap >= 1e9:
                market_cap_str = f"${market_cap/1e9:.2f}B"
            elif market_cap >= 1e6:
                market_cap_str = f"${market_cap/1e6:.2f}M"
            else:
                market_cap_str = f"${market_cap:,.2f}"
        else:
            market_cap_str = "N/A"
        
        # Format volume if available
        if isinstance(volume, (int, float)):
            volume_str = f"{volume:,.0f}"
        else:
            volume_str = "N/A"
        
        result = f"Stock: {company_name} ({symbol.upper()})\n"
        result += f"Current Price: ${current_price}\n"
        result += f"Previous Close: ${previous_close}\n"
        result += f"Volume: {volume_str} shares\n"
        result += f"Market Cap: {market_cap_str}\n"
        
        return result
    except Exception as e:
        return f"Error: Failed to fetch stock data for '{symbol}'. {str(e)}"

def get_market_news(ctx: RunContext[BrainDeps], symbols: Optional[str] = None, limit: int = 10) -> str:
    """
    Get market news articles. Optionally filter by stock symbols.
    
    Args:
        symbols: Comma-separated stock symbols to filter news (e.g., "AAPL,MSFT"). If None, returns general market news.
        limit: Maximum number of news articles to return (default: 10)
    
    Returns:
        Formatted list of market news articles with headlines, sources, dates, and links
    """
    try:
        all_news = []
        
        if symbols:
            # Get news for specified symbols
            symbol_list = [s.strip().upper() for s in symbols.split(",")]
            for symbol in symbol_list[:5]:  # Limit to 5 symbols to avoid too many requests
                try:
                    ticker = yf.Ticker(symbol)
                    news = ticker.news
                    if news:
                        all_news.extend(news)
                except Exception:
                    continue
        else:
            # Get general market news using a market index (SPY)
            try:
                ticker = yf.Ticker("SPY")
                news = ticker.news
                if news:
                    all_news.extend(news)
            except Exception:
                pass
        
        if not all_news:
            return f"No news found for symbols: {symbols or 'general market (SPY)'}"
        
        # Remove duplicates based on title
        seen_titles = set()
        unique_news = []
        for article in all_news:
            title = article.get("title", "")
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_news.append(article)
        
        # Limit results
        news_items = unique_news[:limit]
        
        result = f"Market News ({len(news_items)} articles):\n\n"
        for i, article in enumerate(news_items, 1):
            title = article.get("title", "No headline")
            publisher = article.get("publisher", "Unknown source")
            pub_date = article.get("providerPublishTime")
            link = article.get("link", "")
            
            # Format date
            if pub_date:
                try:
                    date_obj = datetime.fromtimestamp(pub_date)
                    date_str = date_obj.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    date_str = "Unknown date"
            else:
                date_str = "Unknown date"
            
            result += f"{i}. {title}\n"
            result += f"   Source: {publisher}\n"
            result += f"   Date: {date_str}\n"
            if link:
                result += f"   Link: {link}\n"
            result += "\n"
        
        return result
    except Exception as e:
        return f"Error: Failed to fetch news. {str(e)}"

def get_conversation_history(ctx: RunContext[BrainDeps], limit: int = 5) -> str:
    """
    Get recent conversation history.
    
    Args:
        limit: Maximum number of recent conversations to return (default: 5)
    
    Returns:
        Formatted list of recent conversations
    """
    try:
        recent_convs = ctx.deps.memory.get_recent_conversations(count=limit)
        
        if not recent_convs:
            return "No conversation history available."
        
        result = f"Recent Conversations ({len(recent_convs)}):\n\n"
        for i, conv in enumerate(recent_convs, 1):
            timestamp = conv.get("timestamp", "Unknown time")
            # Format timestamp for readability
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                time_str = timestamp
            
            result += f"{i}. [{time_str}]\n"
            result += f"   User: {conv['user_message']}\n"
            result += f"   Agent: {conv['agent_response'][:200]}...\n\n"
        
        return result
    except Exception as e:
        return f"Error: Failed to retrieve conversation history. {str(e)}"
