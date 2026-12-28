from elasticsearch import Elasticsearch


PRODUCT_INDEX = "products"


PRODUCT_INDEX_MAPPING = {
    "mappings": {
        "dynamic": "strict",
        "properties": {
            # Product identity
            "product_id": {"type": "integer"},

            # Product search fields
            "name": {
                "type": "text",
                "fields": {
                    "keyword": {"type": "keyword"}
                }
            },
            "name_normalized": {"type": "keyword"},
            "description": {"type": "text"},
            "brand": {
                "type": "text",
                "fields": {
                    "keyword": {"type": "keyword"}
                }
            },
            "brand_normalized": {"type": "keyword"},

            # Category
            "category_id": {"type": "integer"},
            "category_name": {
                "type": "text",
                "fields": {
                    "keyword": {"type": "keyword"}
                }
            },
            "category_path_ids": {"type": "integer"},

            # Product status
            "status": {"type": "keyword"},
            "is_deleted": {"type": "boolean"},

            # Semantic search
            "search_text": {"type": "text"},
            "embedding": {
                "type": "dense_vector",
                "dims": 384,
                "similarity": "cosine"
            },

            # Variants
            "variants": {
                "type": "nested",
                "properties": {
                    "variant_id": {"type": "integer"},
                    "price": {
                        "type": "scaled_float",
                        "scaling_factor": 100
                    },
                    "color": {"type": "keyword"},
                    "size": {"type": "keyword"},
                    "stock": {"type": "integer"},
                    "reserved_stock": {"type": "integer"},
                    "available_stock": {"type": "integer"}
                }
            },

            # Product specifications
            "attributes": {
                "type": "nested",
                "properties": {
                    "name": {"type": "keyword"},
                    "value": {
                        "type": "text",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    }
                }
            },

            # Primary product image
            "primary_image_url": {
                "type": "keyword",
                "index": False
            }
        }
    }
}

def create_product_index(client: Elasticsearch) -> None:
    """Create the product index when it does not already exist."""

    if client.indices.exists(index=PRODUCT_INDEX):
        return

    client.indices.create(
        index=PRODUCT_INDEX,
        **PRODUCT_INDEX_MAPPING,
    )


    # python -c "from app.modules.search.products.index import *; from app.core.elasticsearch import get_elasticsearch_client; client = get_elasticsearch_client(); create_product_index(client); print(client.indices.get_mapping(index=PRODUCT_INDEX))"


