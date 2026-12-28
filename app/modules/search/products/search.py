from decimal import Decimal
import re

from elasticsearch import Elasticsearch
from ranx import Run, fuse
from sqlalchemy import and_, exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.modules.products.models import Product
from app.modules.search.products.embeddings import generate_embeddings
from app.modules.search.products.index import PRODUCT_INDEX



# Product models
from app.modules.products.models import (
    Product,
    Category,
    ProductImage,
    ProductVariant,
    ProductAttribute,
)

# Import the actual modules containing these models.
from app.modules.wishlist.models import Wishlist
from app.modules.cart.models import CartItem




def search_products_bm25(
    client: Elasticsearch,
    query: str,
    size: int = 10,
) -> list[dict]:
    """Search products using Elasticsearch BM25 keyword relevance."""

    response = client.search(
        index=PRODUCT_INDEX,
        query={
            "multi_match": {
                "query": query,
                "fields": [
                    "name^3",
                    "brand^2",
                    "category_name^2",
                    "search_text",
                ],
                "type": "best_fields",
                "fuzziness": "AUTO",
            }
        },
        size=size,
    )

    return [
        {
            "product_id": int(hit["_id"]),
            "score": hit["_score"],
            "document": hit["_source"],
        }
        for hit in response["hits"]["hits"]
    ]




def search_products_vector(
    client: Elasticsearch,
    query: str,
    size: int = 10,
) -> list[dict]:
    """Search products using semantic similarity of product embeddings."""

    query_embedding = generate_embeddings([query])[0]

    response = client.search(
        index=PRODUCT_INDEX,
        knn={
            "field": "embedding",
            "query_vector": query_embedding,
            "k": size,
            "num_candidates": 100,
        },
        size=size,
    )

    return [
        {
            "product_id": int(hit["_id"]),
            "score": hit["_score"],
            "document": hit["_source"],
        }
        for hit in response["hits"]["hits"]
    ]




def search_products_hybrid(
    client: Elasticsearch,
    query: str,
    size: int = 10,
    rrf_k: int = 60,
) -> list[dict]:
    """Combine BM25 and vector search rankings using RRF."""


    search_client = client.options(request_timeout=30) #default Elasticsearch timeout remains 10 seconds

    bm25_results = search_products_bm25(
        client=search_client,
        query=query,
        size=size,
    )

    vector_results = search_products_vector(
        client=search_client,
        query=query,
        size=size,
    )


    # bm25_results = search_products_bm25(
    #     client=client,
    #     query=query,
    #     size=size,
    # )

    # vector_results = search_products_vector(
    #     client=client,
    #     query=query,
    #     size=size,
    # )

    query_id = "product_search"

    bm25_run = Run({
        query_id: {
            str(result["product_id"]): result["score"]
            for result in bm25_results
        }
    })

    vector_run = Run({
        query_id: {
            str(result["product_id"]): result["score"]
            for result in vector_results
        }
    })

    fused_run = fuse(
        runs=[bm25_run, vector_run],
        method="rrf",
        params={"k": rrf_k},
    )

    fused_results = fused_run.to_dict()[query_id]

    product_documents = {
        result["product_id"]: result["document"]
        for result in bm25_results + vector_results
    }

    ranked_products = sorted(
        fused_results.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    return [
        {
            "product_id": int(product_id),
            "score": score,
            "document": product_documents[int(product_id)],
        }
        for product_id, score in ranked_products[:size]
    ]






def build_product_variant_conditions(filters):
    conditions = [
        ProductVariant.stock > ProductVariant.reserved_stock
    ]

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
            ProductVariant.color.ilike(f"%{filters.color.strip()}%")
        )

    if filters.size:
        conditions.append(
            ProductVariant.size.ilike(f"%{filters.size.strip()}%")
        )

    return conditions


# Fetch the actual product records for IDs
def hydrate_products(
    session,
    ranked_results,
    filters,
    category_id: int | None = None,
) -> list[Product]:

    if not ranked_results:
        return []

    # Preserve the Elasticsearch ranking.
    product_ids = [
        int(result["product_id"])
        for result in ranked_results
    ]

    variant_conditions = build_product_variant_conditions(filters)

    query = (
        select(Product)
        .where(
            Product.id.in_(product_ids),
            Product.status == "active",
            Product.is_deleted.is_(False),
        )
    )

    # Brand filter
    if filters.brand:
        query = query.where(
            Product.brand.ilike(f"%{filters.brand.strip()}%")
        )

    # Category filter: include the selected category and descendants.
    if category_id is not None:
        category_tree = (
            select(Category.id)
            .where(Category.id == category_id)
            .cte("category_tree", recursive=True)
        )

        category_alias = Category.__table__.alias("child_category")

        category_tree = category_tree.union_all(
            select(category_alias.c.id).join(
                category_tree,
                category_alias.c.parent_id == category_tree.c.id,
            )
        )

        query = query.where(
            Product.category_id.in_(
                select(category_tree.c.id)
            )
        )

    # At least one variant must satisfy all variant conditions.
    query = query.where(
        Product.variants.any(
            and_(*variant_conditions)
        )
    )

    # Each requested attribute must match.
    # for attribute in filters.attributes:
    #     query = query.where(
    #         Product.attributes.any(
    #             and_(
    #                 ProductAttribute.attribute_name.ilike(
    #                     attribute.name.strip()
    #                 ),
    #                 ProductAttribute.attribute_value.ilike(
    #                     attribute.value.strip()
    #                 ),
    #             )
    #         )
    #     )



    # to handle space bw 16 and GB:RAM: 16 GB Storage: 512 GB
    # Each requested attribute must match.
    # Ignore whitespace and casing in attribute values.
    for attribute in filters.attributes:
        normalized_value = re.sub(
            r"\s+",
            "",
            attribute.value,
        ).casefold()

        query = query.where(
            Product.attributes.any(
                and_(
                ProductAttribute.attribute_name.ilike(
                    attribute.name.strip()
                ),
                func.regexp_replace(
                    func.lower(ProductAttribute.attribute_value),
                    r"\s+",
                    "",
                    "g",
                ) == normalized_value,
            )
        )
    )

    # Load only variants that satisfy the same conditions.
    query = query.options(
        selectinload(Product.images),
        selectinload(
            Product.variants.and_(
                and_(*variant_conditions)
            )
        ),
        selectinload(Product.attributes),
        selectinload(Product.category),
    )

    query = query.execution_options(populate_existing=True)

    products = session.scalars(query).unique().all()

    # PostgreSQL does not guarantee the Elasticsearch ranking.
    # Restore the original RRF order.
    products_by_id = {
        product.id: product
        for product in products
    }

    return [
        products_by_id[product_id]
        for product_id in product_ids
        if product_id in products_by_id
    ]




