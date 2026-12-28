import re
from rapidfuzz import fuzz


from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.config.database import SessionLocal
from app.core.elasticsearch import get_elasticsearch_client
from app.modules.products.models import (
    Category,
    Product,
    ProductAttribute,
    ProductVariant,
)
from app.modules.ai.agents.product_search.enums import ProductMatchStatus, ProductSortBy
from app.modules.ai.agents.product_search.schemas import ProductSearchFilters, ProductSearchResponse
from app.core.normalize_text import normalize_text
from app.modules.search.products.search import hydrate_products, search_products_hybrid

import logging

logger = logging.getLogger(__name__)


def search_products(
    session: Session,
    query: str,
    filters: ProductSearchFilters,
    category_id: int | None = None,
    limit: int = 4,
) -> list[Product]:

    client = get_elasticsearch_client()

    # Retrieve more candidates than the final response limit.
    candidate_limit = max(limit * 5, 20)

    ranked_results = search_products_hybrid(
        client=client,
        query=query,
        size=candidate_limit,
    )

    # Fetch actual product records and apply PostgreSQL filters.
    products = hydrate_products(
        session=session,
        ranked_results=ranked_results,
        filters=filters,
        category_id=category_id,
    )


    logger.info(
    "Elasticsearch candidates: %s",
        [
        {
            "product_id": item["product_id"],
            "name": item["document"].get("name"),
            "score": item["score"],
        }
        for item in ranked_results
        ],
        )

    products = hydrate_products(
    session=session,
    ranked_results=ranked_results,
    filters=filters,
    category_id=category_id,
    )

    logger.info(
        "PostgreSQL hydrated product IDs: %s",
        [product.id for product in products],
    )


    return products[:limit]


def build_variant_filters(filters: ProductSearchFilters):
    conditions = []

    if filters.min_price is not None:
        conditions.append(
            ProductVariant.price >= filters.min_price
        )

    if filters.max_price is not None:
        conditions.append(
            ProductVariant.price <= filters.max_price
        )

    if filters.color:
        conditions.append(
            ProductVariant.color.ilike(
                f"%{filters.color.strip()}%"
            )
        )

    if filters.size:
        conditions.append(
            ProductVariant.size.ilike(
                f"%{filters.size.strip()}%"
            )
        )

    if filters.in_stock_only:
        conditions.append(
            ProductVariant.stock > ProductVariant.reserved_stock
        )

    return conditions





def get_category_options(session: Session) -> list[dict]:
    """Retrieve category IDs, names and their complete hierarchy paths."""

    categories = session.execute(
        select(
            Category.id,
            Category.name,
            Category.parent_id,
        )
    ).all()

    category_map = {
        category.id: category  #1: (1, "Electronics", None),
        for category in categories
    }

    category_options = []

    for category in categories:
        path = []
        current = category

        while current is not None:
            
            path.append(current.name)

            if current.parent_id is None:
                break

            current = category_map.get(current.parent_id)

        category_options.append({
            "id": category.id,
            "name": category.name,
            "path": " > ".join(reversed(path)),
        })

    return category_options
# list of {
#  products = search_products(   'id': 3,
#     'name': 'Smartphones',
#     'path': 'Electronics > Mobiles > Smartphones'
# }
   

def format_product_results(products: list[Product]) -> list[dict]:
    """Convert product ORM objects into customer-facing product data."""

    results = []

    for product in products:

        results.append({
            "id": product.id,
            "name": product.name,
            "brand": product.brand,
            "description": product.description,
            "category": product.category.name if product.category else None,

            "images": [
                image.image_url
                for image in product.images
            ],

            "attributes": {
                attribute.attribute_name: attribute.attribute_value
                for attribute in product.attributes
            },

            "variants": [
                {
                    "id": variant.id,
                    "price": variant.price,
                    "color": variant.color,
                    "size": variant.size,
                    "available_stock": (
                        variant.stock - variant.reserved_stock
                    ),
                }
                for variant in product.variants
            ],
        })

    return results


def get_products_by_names(
    session: Session,
    product_names: list[str],
) -> list[Product]:
    """Retrieve active, available products by their exact normalized names."""

    normalized_names = {
        normalize_text(name)
        for name in product_names
        if name and name.strip()
    }

    if not normalized_names:
        return []

    available_variant = exists(
        select(ProductVariant.id).where(
            ProductVariant.product_id == Product.id,
            ProductVariant.stock > ProductVariant.reserved_stock,
        )
    )

    query = (
        select(Product)
        .where(
            Product.status == "active",
            Product.is_deleted.is_(False),
            Product.name_normalized.in_(normalized_names),
            available_variant,
        )
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
            selectinload(Product.category),
        )
    )

    return session.scalars(query).unique().all()



def find_product_candidates(
    session: Session,
    product_names: list[str],
) -> dict[str, list[Product]]:
    """Find active, available products matching the requested names."""

    product_names = list(dict.fromkeys(
        name.strip()
        for name in product_names
        if name and name.strip()
    ))

    candidates = {}

    available_variant = exists(
        select(ProductVariant.id).where(
            ProductVariant.product_id == Product.id,
            ProductVariant.stock > ProductVariant.reserved_stock,
        )
    )

    for requested_name in product_names:
        terms = requested_name.split()

        conditions = [
            or_(
                Product.name.ilike(f"%{term}%"),
                Product.brand.ilike(f"%{term}%"),
            )
            for term in terms
        ]

        query = select(Product).where(
            Product.status == "active",
            Product.is_deleted.is_(False),
            and_(*conditions),
            available_variant,
        )

        candidates[requested_name] = session.scalars(query).all()

    return candidates




def normalize_product_text(value: str) -> str:
    """Normalize product text for consistent matching."""
    value = value.casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())



# normalize_product_text("Samsung Galaxy S25")
# # samsung galaxy s25

# normalize_model_name("Samsung Galaxy S25", "Samsung")
# # galaxy s25


def normalize_model_name(
    value: str,
    brand: str | None = None,
) -> str:
    """Remove the brand prefix and normalize the remaining model name."""

    model_name = normalize_product_text(value)
    brand_name = normalize_product_text(brand or "")

    if brand_name:
        model_name = re.sub(
            rf"^{re.escape(brand_name)}\s*",
            "",
            model_name,
        ).strip()

    return model_name



def check_product_matches(
    candidates: dict[str, list[Product]],
) -> dict:
    """Match requested product names against available database products."""

    matched_products = []
    missing_products = []
    ambiguous_products = {}

    used_product_ids = set()

    for requested_name, products in candidates.items():
        requested_text = normalize_product_text(requested_name)
        requested_tokens = set(requested_text.split())

        unique_products = {
            product.id: product
            for product in products
        }

        ranked_products = []

        for product in unique_products.values():
            if product.id in used_product_ids:
                continue

            product_name = normalize_product_text(product.name)
            brand = normalize_product_text(product.brand or "")

            product_tokens = set(product_name.split())
            brand_tokens = set(brand.split())

            # Remove brand tokens from the requested model name.
            model_tokens = requested_tokens - brand_tokens

            if not model_tokens:
                continue

            # Every requested model token must exist in the product name.
            if not model_tokens.issubset(product_tokens):
                continue

            # Prefer the candidate with fewer additional name tokens.
            extra_tokens = len(product_tokens - model_tokens)
            score = 100 - (extra_tokens * 10)

            ranked_products.append((score, product))

        if not ranked_products:
            missing_products.append(requested_name)
            continue

        ranked_products.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        best_score, best_product = ranked_products[0]

        # Multiple equally ranked candidates need clarification.
        equally_ranked = [
            product
            for score, product in ranked_products
            if score == best_score
        ]

        if len(equally_ranked) > 1:
            ambiguous_products[requested_name] = equally_ranked
            continue

        matched_products.append(best_product)
        used_product_ids.add(best_product.id)

    return {
        "matched_products": matched_products,
        "missing_products": missing_products,
        "ambiguous_products": ambiguous_products,
    }


# Samsung S25 versus Galaxy S25