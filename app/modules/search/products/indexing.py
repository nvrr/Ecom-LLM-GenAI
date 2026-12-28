from sqlalchemy import any_, literal, select
from sqlalchemy.orm import Session, aliased, selectinload
from sqlalchemy.dialects.postgresql import array
from elasticsearch.helpers import bulk
from elasticsearch import Elasticsearch
import logging
from elasticsearch.helpers import streaming_bulk

from app.modules.products.models import Category, Product
from app.modules.search.products.embeddings import generate_embeddings
from app.modules.search.products.index import PRODUCT_INDEX
from app.modules.wishlist.models import Wishlist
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



logger = logging.getLogger(__name__)


def get_products_for_indexing(
    db: Session,
    last_product_id: int = 0,
    batch_size: int = 50,
) -> list[Product]:
    """Fetch the next batch of products for Elasticsearch indexing."""

    statement = (
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.attributes),
        )
        .where(
            Product.is_deleted.is_(False),
            Product.id > last_product_id,
        )
        .order_by(Product.id)
        .limit(batch_size)
    )

    return db.scalars(statement).all()


def get_all_product_batches(
    db: Session,
    batch_size: int = 50,
):
    """Yield products in batches until all eligible products are fetched."""

    last_product_id = 0

    while True:
        products = get_products_for_indexing(
            db=db,
            last_product_id=last_product_id,
            batch_size=batch_size,
        )

        if not products:
            break

        yield products

        last_product_id = products[-1].id



def prepare_product_document(
    product: Product,
    category_paths: dict[int, list[int]],
) -> dict:

    """Convert a product and its relationships into an Elasticsearch document."""

    # Get category information
    category_name = product.category.name if product.category else None

    category_path_ids = category_paths.get(product.category_id, [])
    
    variants = [
        {
            "variant_id": variant.id,
            "price": float(variant.price),
            "color": variant.color,
            "size": variant.size,
            "stock": variant.stock,
            "reserved_stock": variant.reserved_stock,
            "available_stock": variant.stock - variant.reserved_stock,
        }
        for variant in product.variants
    ]

    attributes = [
        {
            "name": attribute.attribute_name,
            "value": attribute.attribute_value,
        }
        for attribute in product.attributes
    ]

    primary_image = next(
        (image for image in product.images if image.is_primary),
        None,
    )

    attribute_text = " ".join(
        f"{attribute['name']} {attribute['value']}"
        for attribute in attributes
    )

    search_fields = [
        product.name,
        product.brand,
        category_name,
        product.description,
        attribute_text,
    ]

    search_text = " ".join(
        value for value in search_fields if value
    )

    return {
        "product_id": product.id,
        "name": product.name,
        "name_normalized": product.name_normalized,
        "description": product.description,
        "brand": product.brand,
        "brand_normalized": product.brand_normalized,
        "category_id": product.category_id,
        "category_name": category_name,
        "category_path_ids": category_path_ids,
        "status": product.status,
        "is_deleted": product.is_deleted,
        "search_text": search_text,
        "variants": variants,
        "attributes": attributes,
        "primary_image_url": (
            primary_image.image_url if primary_image else None
        ),
    }



def prepare_product_documents(
    products: list[Product],
    category_paths: dict[int, list[int]],
) -> list[dict]:
    """Prepare Elasticsearch documents with product embeddings."""

    embeddings = generate_product_batch_embeddings(products)

    documents = []

    for product, embedding in zip(products, embeddings):

        document = prepare_product_document(
            product,
            category_paths,
        )

        document["embedding"] = embedding

        documents.append(document)

    return documents



def get_all_parents_of_category_hierarchies_paths(db: Session) -> dict[int, list[int]]:
    """Get root-to-leaf category paths for products."""

    # Step 1: Get unique category IDs used by products.
    product_categories = (
        select(Product.category_id)
        .where(Product.is_deleted.is_(False))
        .distinct()
        .cte("product_categories")
    )

    # Step 2: Get each product category and its immediate parent.
    category_paths = (
        select(
            product_categories.c.category_id,
            Category.id.label("ancestor_id"),
            Category.parent_id,
            literal(0).label("depth"),
        )
        .join(
            Category,
            Category.id == product_categories.c.category_id,
        )
        .cte("category_paths", recursive=True)
    )

    # Step 3: Find the next parent category repeatedly.
    parent = aliased(Category)

    parent_query = (
        select(
            category_paths.c.category_id,
            parent.id.label("ancestor_id"),
            parent.parent_id,
            (category_paths.c.depth + 1).label("depth"),
        )
        .join(
            parent,
            parent.id == category_paths.c.parent_id,
        )
    )

    category_paths = category_paths.union_all(parent_query)

    # Step 4: Get the paths, root category first.
    statement = (
        select(
            category_paths.c.category_id,
            category_paths.c.ancestor_id,
        )
        .order_by(
            category_paths.c.category_id,
            category_paths.c.depth.desc(),
        )
    )

    rows = db.execute(statement).all()

    # Step 5: Convert database results into a dictionary.
    result = {}

    for row in rows:
        if row.category_id not in result:
            result[row.category_id] = []

        result[row.category_id].append(row.ancestor_id)

    return result



def bulk_index_products(
    db: Session,
    client: Elasticsearch,
    batch_size: int = 50,
) -> dict:
    """Index all eligible products into Elasticsearch in batches."""

    category_paths = get_all_parents_of_category_hierarchies_paths(db)

    total_count = 0
    success_count = 0
    failed_products = []

    for products in get_all_product_batches(
        db=db,
        batch_size=batch_size,
    ):
        documents = prepare_product_documents(
            products,
            category_paths,
        )

        actions = [
            {
                "_index": PRODUCT_INDEX,
                "_id": document["product_id"],
                "_source": document,
            }
            for document in documents
        ]

        for success, result in streaming_bulk(
            client,
            actions,
            chunk_size=batch_size,
            max_retries=3,
            initial_backoff=1,
            max_backoff=8,
            retry_on_status=(429,),
            raise_on_error=False,
            raise_on_exception=True,
        ):
            total_count += 1

            if success:
                success_count += 1
                continue

            operation = next(iter(result))
            error_details = result[operation]

            failed_product = {
                "product_id": error_details.get("_id"),
                "status": error_details.get("status"),
                "error": error_details.get("error"),
            }

            failed_products.append(failed_product)

            logger.error(
                "Failed to index product ID %s: %s",
                failed_product["product_id"],
                failed_product["error"],
            )

    # Make successfully indexed documents searchable.
    client.indices.refresh(index=PRODUCT_INDEX)

    failed_count = len(failed_products)

    logger.info(
        "Product indexing completed. Total: %d, Successful: %d, Failed: %d",
        total_count,
        success_count,
        failed_count,
    )

    return {
        "total": total_count,
        "successful": success_count,
        "failed": failed_count,
        "failed_products": failed_products,
    }


def prepare_embedding_text(product: Product) -> str:
    """Build searchable text for generating a product embedding."""

    category_name = product.category.name if product.category else None

    attributes = " ".join(
        f"{attribute.attribute_name} {attribute.attribute_value}"
        for attribute in product.attributes
    )

    search_fields = [
        product.name,
        product.brand,
        category_name,
        product.description,
        attributes,
    ]

    return " ".join(
        value for value in search_fields if value
    )

def generate_product_batch_embeddings(
    products: list[Product],
) -> list[list[float]]:
    """Generate one embedding for each product in a batch."""

    texts = [
        prepare_embedding_text(product)
        for product in products
    ]

    return generate_embeddings(texts)


#     This file will handle:
# - Fetching products from PostgreSQL.
# - Preparing Elasticsearch documents.
# - Generating product embeddings.
# - Bulk indexing into Elasticsearch.