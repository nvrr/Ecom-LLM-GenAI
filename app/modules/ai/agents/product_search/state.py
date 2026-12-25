
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from app.modules.ai.agents.product_search.schemas import (
    ProductAgentUnderstanding,
    ProductSearchResult,
)


class ProductAgentState(TypedDict, total=False):
    """Stores conversation and workflow data throughout the product assistant."""

    # Conversation
    conversation_summary: str
    messages: Annotated[list[AnyMessage], add_messages]
    # Customer input
    question: str
    # Rewritten question used by the agent
    standalone_question: str

    # Request understanding
    understanding: ProductAgentUnderstanding

    # Product search
    category_id: int | None
    products: list[ProductSearchResult]

    # Product matching and comparison
    matched_products: list[ProductSearchResult]
    missing_products: list[str]
    ambiguous_products: dict[str, list[ProductSearchResult]]

    # Customer response
    response: str
