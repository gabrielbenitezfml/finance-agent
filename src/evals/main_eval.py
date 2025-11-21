import asyncio
from typing import Any
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import LLMJudge
from src.agent.graph import run_brain_agent_async
from src.agent.deps import BrainDeps
from src.infra.db import DatabaseManager
from src.security.pii import PIIGuard
from src.memory.episodic import EpisodicMemory
from src.config import settings
from src.infra.observability import setup_observability

# Configure LLMJudge to use the same model as the agent
EVAL_MODEL = settings.model

async def main():
    # Initialize observability
    setup_observability()
    # Setup Dependencies - Use production DB paths to test with ingested documents
    # Change to test paths if you want isolated test runs
    db_manager = DatabaseManager(
        sqlite_path="brain.db", 
        chroma_path="./brain_chroma_db"
    )
    db_manager.connect()
    pii_guard = PIIGuard()
    episodic_memory = EpisodicMemory(storage_dir="./test_agent_memory")
    deps = BrainDeps(db=db_manager, pii=pii_guard, memory=episodic_memory)

    # Define Dataset with revenue queries for ingested companies
    cases = [
        Case(
            name="mader_revenue",
            inputs="What is the revenue for Mader?",
            expected_output="872 million",
            metadata={"company": "Mader", "query_type": "revenue"},
            evaluators=(
                LLMJudge(
                    rubric="The response should contain revenue information for Mader Group from the ingested financial documents. It should include specific revenue figures, time periods, and be based on the retrieved financial data.",
                    model=EVAL_MODEL,
                ),
            ),
        ),
        Case(
            name="google_revenue",
            inputs="What is Google's revenue?",
            expected_output="350 billion",
            metadata={"company": "Google", "query_type": "revenue"},
            evaluators=(
                LLMJudge(
                    rubric="The response should contain revenue information for Google/Alphabet from the ingested financial documents. It should include specific revenue figures, time periods, and be based on the retrieved financial data.",
                    model=EVAL_MODEL,
                ),
            ),
        ),
        Case(
            name="meta_revenue",
            inputs="What is Meta's revenue in 2024?",
            expected_output="164.5 billion",
            metadata={"company": "Meta", "query_type": "revenue", "year": "2024"},
            evaluators=(
                LLMJudge(
                    rubric="The response should contain revenue information for Meta (Facebook) from 2024 based on the ingested financial documents. It should include specific revenue figures and be based on the retrieved financial data.",
                    model=EVAL_MODEL,
                ),
            ),
        ),
    ]
    
    dataset = Dataset(
        name="brain_agent_evals",
        cases=cases,
        evaluators=[
            LLMJudge(
                rubric="The agent should accurately retrieve and present financial information from ingested PDF documents. Responses should be based on the actual data retrieved, not general knowledge.",
                model=EVAL_MODEL,
            ),
        ],
    )

    # Wrapper to run the agent asynchronously
    async def target_function(input_data: str) -> str:
        return await run_brain_agent_async(input_data, deps)

    # Run Evaluation
    print("Running evaluation...")
    print(f"Testing with {len(cases)} cases")
    print(f"Using model: {EVAL_MODEL}")
    print("-" * 60)
    
    results = await dataset.evaluate(target_function)
    
    print("\n" + "=" * 60)
    print("Evaluation complete!")
    print("=" * 60)
    results.print()

if __name__ == "__main__":
    asyncio.run(main())

