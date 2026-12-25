from app.config.database import SessionLocal
from app.core.llm import get_llm
import logging
from langchain_core.messages import AIMessage, RemoveMessage

from app.modules.ai.agents.product_search.enums import ProductAgentIntent
from app.modules.ai.agents.product_search.prompts import (
    product_understanding_prompt,product_response_prompt,product_comparison_prompt
)

from app.modules.ai.agents.product_search.schemas import (
    ProductAgentUnderstanding,
    ProductSearchResponse,
)

from app.modules.ai.agents.product_search.service import match_product_category
from app.modules.ai.agents.product_search.state import (
    ProductAgentState,
)
from app.modules.ai.agents.product_search.tools import check_product_matches, find_product_candidates, format_product_results, get_category_options, get_products_by_names, search_products
from app.modules.ai.agents.product_search.prompts import (
    conversation_summary_prompt,product_question_rewrite_prompt
)


logger = logging.getLogger(__name__)




def prepare_turn(state: ProductAgentState) -> dict:
    """Prepare clean workflow data for the customer's latest question."""

    return {
        "standalone_question": "",
        "products": [],
        "matched_products": [],
        "missing_products": [],
        "ambiguous_products": {},
        "category_id": None,
        "understanding": None,
        "response": "",
    }


def save_assistant_message(state: ProductAgentState) -> dict:
    """Save the complete assistant response in conversation history."""

    assistant_response = ProductSearchResponse(
        message=state["response"],
        products=state.get("products", []),
    )

    return {
        "messages": [
            AIMessage(
                content=assistant_response.model_dump_json()
            )
        ]
    }


def manage_conversation_memory(state: ProductAgentState) -> dict:
    """Summarize older messages while retaining recent conversation history."""

    messages = state.get("messages", [])
    max_recent_messages = 10

    if len(messages) <= max_recent_messages:
        return {}

    old_messages = messages[:-max_recent_messages]

    if any(message.id is None for message in old_messages):
        logger.warning(
            "Skipping conversation summarization because some messages have no IDs."
        )
        return {}

    formatted_history = "\n".join(
        f"{message.type}: {message.content}"
        for message in old_messages
    )

    summary_chain = conversation_summary_prompt | get_llm()

    summary = summary_chain.invoke({
        "existing_summary": state.get("conversation_summary", ""),
        "old_messages": formatted_history,
    })

    return {
        "conversation_summary": summary.content,
        "messages": [
            RemoveMessage(id=message.id)
            for message in old_messages
        ],
    }


def handle_unsupported(state: ProductAgentState) -> dict:
    """Respond to requests outside the product assistant's scope."""

    return {
        "response": (
            "I can help with product searches, comparisons, "
            "and product-related questions."
        )
    }


def rewrite_product_question(state: ProductAgentState) -> dict:
    """Resolve follow-up references using previous conversation."""

    messages = state.get("messages", [])

    recent_messages = messages[-11:-1]

    chat_history = "\n".join(
        f"{message.type}: {message.content}"
        for message in recent_messages
    )

    chain = product_question_rewrite_prompt | get_llm()

    rewritten_question = chain.invoke({
        "conversation_summary": state.get("conversation_summary", ""),
        "chat_history": chat_history,
        "question": state["question"],
    })

    question = rewritten_question.content.strip()

    logger.info("Rewritten product question: %s", question)

    return {
    "standalone_question": question or state["question"]
    }



def understand_request(state: ProductAgentState) -> dict:
    """Extract customer intent and requirements from the standalone question."""

    structured_llm = get_llm().with_structured_output(
        ProductAgentUnderstanding,
        method="json_mode",
    )

    chain = product_understanding_prompt | structured_llm

    understanding = chain.invoke({
        # "conversation_summary": state.get("conversation_summary", ""),
        # "chat_history": state.get("messages", [])[-11:-1],
        "question": state["standalone_question"],
    })

    logger.info(
        "Product understanding: %s",
        understanding.model_dump(),
    )

    return {
        "understanding": understanding
    }



def resolve_category(state: ProductAgentState) -> dict:
    """Resolve the customer's category phrase to a database category ID."""

    category = state["understanding"].filters.category

    if not category:
        return {"category_id": None}

    with SessionLocal() as session:
        category_options = get_category_options(session)

    category_id = match_product_category(
        category=category,
        category_options=category_options,
    )

    return {"category_id": category_id}

def retrieve_products(state: ProductAgentState) -> dict:
    """Retrieve products matching the customer's extracted requirements."""

    understanding = state["understanding"]

    with SessionLocal() as session:
        products = search_products(
            session=session,
            filters=understanding.filters,
            category_id=state.get("category_id"),
        )

        results = format_product_results(products)

    return {
        "products": results
    }


def generate_response(state: ProductAgentState) -> dict:
    """Generate a response grounded in retrieved product data."""

    products = state.get("products", [])

    logger.info("Retrieved product count: %d", len(products))
    logger.info("Retrieved products: %s", products)

    if not products:
        return {
            "response": "Sorry, I couldn't find any products matching your requirements."
        }

    chain = product_response_prompt | get_llm()

    response = chain.invoke({
        "question": state["standalone_question"],
        "products": products,
    })

    logger.info("Generated product response: %s", response.content)

    return {"response": response.content}


def route_by_intent(state: ProductAgentState) -> str:
    """Select the workflow based on the customer's intent."""

    intent = state["understanding"].intent

    if intent == ProductAgentIntent.PRODUCT_SEARCH:
        return "product_search"

    if intent == ProductAgentIntent.PRODUCT_COMPARISON:
        return "product_comparison"

    return "unsupported"


def retrieve_comparison_products(state: ProductAgentState) -> dict:
    """Retrieve products explicitly requested for comparison."""

    product_names = state["understanding"].product_names

    with SessionLocal() as session:
        products = get_products_by_names(
            session=session,
            product_names=product_names,
        )

        results = format_product_results(products)

    return {
        "products": results
    }


def resolve_comparison_products(state: ProductAgentState) -> dict:
    """Find and classify products requested for comparison."""

    product_names = state["understanding"].product_names

    with SessionLocal() as session:
        candidates = find_product_candidates(
            session=session,
            product_names=product_names,
        )

        matches = check_product_matches(candidates)

        matched_products = format_product_results(
            matches["matched_products"]
        )

        ambiguous_products = {
            name: format_product_results(products)
            for name, products in matches["ambiguous_products"].items()
        }
        
        print(f"resolve_comparison_products node executed  {matched_products} {matches["missing_products"]}  {ambiguous_products}   ")

        logger.info("Matched products: %s", matched_products)
        logger.info("Missing products: %s", matches["missing_products"])
        logger.info("Ambiguous products: %s", ambiguous_products)

    return {
        "matched_products": matched_products,
        "missing_products": matches["missing_products"],
        "ambiguous_products": ambiguous_products,
    }


def generate_comparison_response(state: ProductAgentState) -> dict:
    """Generate a customer-facing product comparison response."""

    products = state.get("matched_products", [])
    missing_products = state.get("missing_products", [])
    ambiguous_products = state.get("ambiguous_products", {})

    if not products and not ambiguous_products:
        return {
            "response": "I couldn't find any matching products to compare.",
            "products": [],
        }

    chain = product_comparison_prompt | get_llm()

    response = chain.invoke({
        "question": state["question"],
        "products": products,
        "missing_products": missing_products,
        "ambiguous_products": ambiguous_products,
    })

    return {
        "response": response.content,
        "products": products,
    }

