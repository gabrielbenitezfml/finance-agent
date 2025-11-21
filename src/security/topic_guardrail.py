"""
Topic guardrail to ensure the agent only responds to finance-related queries.
Uses the guardrails library for validation.
"""
import warnings
from typing import Dict, Optional
from guardrails import Guard, OnFailAction
from guardrails.validators import (
    FailResult,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)

# Suppress guardrails event loop warning
warnings.filterwarnings("ignore", message="Could not obtain an event loop.*", category=UserWarning)

# Finance-related keywords that indicate finance topics
FINANCE_KEYWORDS = [
    "revenue", "earnings", "profit", "income", "expense", "budget",
    "financial", "finance", "accounting", "investment", "stock", "bond",
    "market", "trading", "banking", "economic", "balance sheet",
    "cash flow", "quarterly", "annual report", "financial statement",
    "company", "corporation", "business", "mader", "meta", "google",
    "alphabet", "facebook", "financials", "assets", "liabilities",
    "equity", "dividend", "valuation", "merger", "acquisition",
    "stock price", "share price", "ticker", "aapl", "msft", "googl",
    "market news", "stock market", "nasdaq", "nyse", "s&p", "dow"
]

# Operational commands that should always be allowed
OPERATIONAL_KEYWORDS = [
    "list", "show", "ingest", "add", "upload", "remember",
    "what pdfs", "what documents", "available", "help",
    "conversation", "conversations", "last", "previous", "past",
    "history", "what did", "what was", "tell me about", "recall"
]


@register_validator(name="finance-topic", data_type="string")
class FinanceTopicValidator(Validator):
    """
    Validator that checks if a query is finance-related or an operational command.
    """
    
    def __init__(
        self,
        finance_keywords: Optional[list] = None,
        operational_keywords: Optional[list] = None,
        on_fail: Optional[callable] = None,
        **kwargs
    ):
        super().__init__(on_fail=on_fail, **kwargs)
        self.finance_keywords = finance_keywords or FINANCE_KEYWORDS
        self.operational_keywords = operational_keywords or OPERATIONAL_KEYWORDS
    
    def _validate(self, value: str, metadata: Dict) -> ValidationResult:
        """
        Validate that the query is finance-related or an operational command.
        
        Args:
            value: The user query string
            metadata: Additional metadata (unused here)
        
        Returns:
            PassResult if valid, FailResult if not finance-related
        """
        query_lower = value.lower()
        
        # Always allow operational commands
        if any(keyword in query_lower for keyword in self.operational_keywords):
            return PassResult()
        
        # Check if query contains finance-related keywords
        found_keywords = [
            keyword for keyword in self.finance_keywords 
            if keyword in query_lower
        ]
        
        if found_keywords:
            return PassResult()
        
        # Query is not finance-related
        return FailResult(
            error_message=(
                f"This agent is specialized for finance-related queries only. "
                f"Your query does not appear to be about finance topics. "
                f"Please ask questions about financial documents, revenue, earnings, "
                f"or other finance topics. "
                f"You can also use operational commands like 'list PDFs' or 'ingest [filename].pdf'."
            )
        )


# Create the guard instance
_finance_guard: Optional[Guard] = None


def get_finance_guard() -> Guard:
    """Get or create the finance topic guard (lazy initialization)."""
    global _finance_guard
    if _finance_guard is None:
        _finance_guard = Guard().use(
            FinanceTopicValidator(),
            on_fail=OnFailAction.EXCEPTION
        )
    return _finance_guard


def validate_finance_query(query: str) -> str:
    """
    Validate that a query is finance-related or an operational command.
    
    Args:
        query: The user's query string
    
    Returns:
        The validated query string
    
    Raises:
        ValueError: If the query is not finance-related and not an operational command
    """
    guard = get_finance_guard()
    
    try:
        # Validate the query using the guard
        # Guard.validate will raise an exception if validation fails
        validated_result = guard.validate(query, metadata={})
        # Return the validated query
        return validated_result if isinstance(validated_result, str) else query
    except Exception as e:
        # If validation fails, extract the error message
        error_msg = str(e)
        # Check if it's our finance-related error
        if "finance-related" in error_msg.lower() or "finance topic" in error_msg.lower():
            raise ValueError(error_msg) from e
        # For other errors, wrap in ValueError
        raise ValueError(
            f"Validation error: {error_msg}. "
            f"Please ensure your query is finance-related or an operational command."
        ) from e
