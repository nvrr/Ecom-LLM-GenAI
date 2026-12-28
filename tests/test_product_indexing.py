


# python -c "from app.core.elasticsearch import get_elasticsearch_client; client = get_elasticsearch_client(); print(client.count(index='products')); print(client.search(index='products', query={'match_all': {}}, size=2))"

# python -m tests.test_product_indexing

from app.config.database import SessionLocal
from app.core.elasticsearch import get_elasticsearch_client
from app.modules.search.products.indexing import bulk_index_products


def test_product_indexing():
    client = get_elasticsearch_client()

#     client = get_elasticsearch_client().options(
#     request_timeout=60
# )

    with SessionLocal() as db:
        result = bulk_index_products(
            db=db,
            client=client,
            batch_size=5,
        )

    print("\nProduct indexing result:")
    print(result)

    print("\nElasticsearch product count:")
    print(client.count(index="products")["count"])


if __name__ == "__main__":
    test_product_indexing()



# python -m tests.test_product_indexing

# We need to confirm that Elasticsearch contains the expected fields and that the embedding has 384 dimensions.
# python -c "from app.core.elasticsearch import get_elasticsearch_client; c=get_elasticsearch_client(); r=c.search(index='products', query={'match_all':{}}, size=1); d=r['hits']['hits'][0]['_source']; print('Product document:'); print({k:v for k,v in d.items() if k!='embedding'}); print('Embedding dimensions:', len(d.get('embedding', [])))"





# Search without retrieving embeddings
# python -c "from app.core.elasticsearch import get_elasticsearch_client; c=get_elasticsearch_client().options(request_timeout=30); r=c.search(index='products', query={'match_all':{}}, size=1, source_excludes=['embedding']); print(r['hits']['hits'][0]['_source'])"


# {'product_id': 322, 'name': 'iPhone 17', 'name_normalized': 'iphone 17', 'description': 'Apple iPhone 17 smartphone with modern performance, camera features and everyday connectivity.', 'brand': 'Apple', 'brand_normalized': 'apple', 'category_id': 4, 'category_name': 'iPhone', 'category_path_ids': [1, 2, 3, 4], 'status': 'active', 'is_deleted': False, 'search_text': 'iPhone 17 Apple iPhone Apple iPhone 17 smartphone with modern performance, camera features and everyday connectivity. Network 5G RAM 8GB Storage 128GB', 'variants': [{'variant_id': 1002, 'price': 79999.0, 'color': 'Black', 'size': None, 'stock': 4, 'reserved_stock': 0, 'available_stock': 4}, {'variant_id': 1003, 'price': 79999.0, 'color': 'White', 'size':None, 'stock': 5, 'reserved_stock': 0, 'available_stock': 5}], 'attributes': [{'name': 'Network', 'value': '5G'}, {'name': 'RAM', 'value': '8GB'}, {'name':'Storage', 'value': '128GB'}], 'primary_image_url':'https://cdn.jiostore.online/v2/jmd-asp/jdprod/wrkr/products/pictures/item/free/resize-w:540/apple/494833068/0/C7pL1CSkWg-1ZHtiM-g_-Apple-iPhone-18-Pro-Max-Black-494833068-i-1.jpg'}


