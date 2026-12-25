from sqlalchemy.orm import Session

from app.modules.ai.agents.product_search.tools import  format_product_results, search_products
from app.modules.ai.agents.product_search.enums import ProductAgentIntent
from app.core.llm import get_llm
from app.modules.ai.agents.product_search.prompts import (
    product_understanding_prompt,
)
from app.modules.ai.agents.product_search.schemas import (
    ProductAgentUnderstanding,
    ProductSearchResponse,
)
from app.modules.ai.agents.product_search.schemas import ProductSearchFilters, CategoryMatch
from app.modules.ai.agents.product_search.prompts import category_matching_prompt



def understand_product_request(
    question: str,
) -> ProductAgentUnderstanding:
    """Extract customer intent and product filters from a natural-language request."""

    structured_llm = get_llm().with_structured_output(
        ProductAgentUnderstanding
    )

    chain = product_understanding_prompt | structured_llm

    return chain.invoke({"question": question})



def match_product_category(
    category: str,
    category_options: list[dict],
) -> int | None:
    """Match a customer category phrase with an available database category."""

    structured_llm = get_llm().with_structured_output(CategoryMatch)

    chain = category_matching_prompt | structured_llm

    result = chain.invoke({
        "category": category,
        "category_options": category_options,
    })

    valid_ids = {item["id"] for item in category_options}

    if result.category_id not in valid_ids:
        return None

    print(f"category_options: {category_options} /n /n category: {category} /n /n")
    return result.category_id



def create_product_search_response(products: list) -> ProductSearchResponse:
    """Create a validated response containing formatted product results."""

    formatted_products = format_product_results(products)

    if not formatted_products:
        return ProductSearchResponse(
            message="No matching products found.",
            products=[],
        )

    return ProductSearchResponse(
        message=f"Found {len(formatted_products)} matching products.",
        products=formatted_products,
    )



def search_products_for_request(
    question: str,
    session: Session,
    category_options: list[dict],
) -> ProductSearchResponse:
    """Understand a customer request, search products and create a response."""

    understanding = understand_product_request(question)

    print(f"understanding111: {understanding}")

    if understanding.clarification_question:
        return ProductSearchResponse(
            message=understanding.clarification_question,
        )

    if understanding.intent != ProductAgentIntent.PRODUCT_SEARCH:
        return ProductSearchResponse(
            message="This request is not a product search.",
        )

    category_id = None

    if understanding.filters.category:
        category_id = match_product_category(
            category=understanding.filters.category,
            category_options=category_options,
        )

    products = search_products(
        session=session,
        filters=understanding.filters,
        category_id=category_id,
    )

    return create_product_search_response(products)




# Customer question

# "Show Samsung phones under 50000"

# 1. understand_product_request()

# Groq extracts intent, brand, category and price.

# 2. match_product_category()

# Matches "phones" to a database category ID.

# 3. search_products()

# SQLAlchemy retrieves matching products.

# 4. format_product_results()

# Converts ORM objects into dictionaries.

# 5. create_product_search_response()

# Validates and returns ProductSearchResponse.