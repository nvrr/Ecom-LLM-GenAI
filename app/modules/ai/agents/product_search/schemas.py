
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator

from app.modules.ai.agents.product_search.enums import (
    ProductAgentIntent,
    ProductSortBy,
)


class ProductSearchRequest(BaseModel):
    """Represents a customer's product search request."""

    question: str = Field(min_length=1, max_length=1000)


    

class ProductAttributeFilter(BaseModel):
    """Represents a product specification filter such as RAM or storage."""

    name: str = Field(
        min_length=1,
        max_length=100,
        description="Attribute name, such as RAM or storage.",
    )

    value: str = Field(
        min_length=1,
        max_length=255,
        description="Required attribute value, such as 8 GB or 256 GB.",
    )


from pydantic import BaseModel, Field, field_validator


class ProductSearchFilters(BaseModel):
    """Contains the filters extracted from a customer's search."""

    keyword: str | None = None
    brand: str | None = None
    category: str | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    color: str | None = None
    size: str | None = None
    attributes: list[ProductAttributeFilter] = Field(default_factory=list)
    in_stock_only: bool = True
    sort_by: ProductSortBy | None = None

    @field_validator("attributes", mode="before")
    @classmethod
    def default_attributes(cls, value):
        """Use an empty list when no attributes are provided."""
        return value if value is not None else []

    @model_validator(mode="after")
    def validate_price_range(self):
        """Ensure the minimum price does not exceed the maximum price."""

        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
            ):
            raise ValueError("Minimum price cannot exceed maximum price.")

        return self


    

class ProductAgentUnderstanding(BaseModel):
    """Represents the intent and information extracted from a customer query."""

    intent: ProductAgentIntent
    filters: ProductSearchFilters = Field(
        default_factory=ProductSearchFilters
    )
    product_names: list[str] | None = None
    clarification_question: str | None = None

    @field_validator("product_names", mode="before")
    @classmethod
    def default_product_names(cls, value):
        return value if value is not None else []

    @field_validator("filters", mode="before")
    @classmethod
    def default_filters(cls, value):
        return value if value is not None else {}


class CategoryMatch(BaseModel):
    """Represents the category selected for a customer product search."""

    category_id: int | None = None



class ProductVariantResult(BaseModel):
    """Represents an available product variant."""

    id: int
    price: Decimal
    color: str | None = None
    size: str | None = None
    available_stock: int


class ProductSearchResult(BaseModel):
    """Represents a product returned by the product assistant."""

    id: int
    name: str
    brand: str | None = None
    description: str | None = None
    category: str | None = None
    images: list[str] = Field(default_factory=list)
    attributes: dict[str, str] = Field(default_factory=dict)
    variants: list[ProductVariantResult] = Field(default_factory=list)


class ProductSearchResponse(BaseModel):
    """Represents the complete product search response."""

    message: str
    products: list[ProductSearchResult] = Field(default_factory=list)
    





    