
from enum import Enum


class ProductAgentIntent(str, Enum):
    """Supported operations of the product assistant."""

    PRODUCT_SEARCH = "product_search"
    PRODUCT_COMPARISON = "product_comparison"
    PRODUCT_QUESTION = "product_question"


class ProductSortBy(str, Enum):
    """Supported sorting options for product search results."""

    PRICE_LOW_TO_HIGH = "price_low_to_high"
    PRICE_HIGH_TO_LOW = "price_high_to_low"


class ProductMatchStatus(str, Enum):
    MATCHED = "matched"
    AMBIGUOUS = "ambiguous"
    NOT_FOUND = "not_found"


    