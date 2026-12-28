# from app.modules.ai.agents.product_search.nodes import (
#     understand_request,
# )


# state = {
#     "question": "Show Samsung phones under 50000 with 8GB RAM"
# }

# result = understand_request(state)

# print(result["understanding"].model_dump())



# {'intent': <ProductAgentIntent.PRODUCT_SEARCH: 'product_search'>, 'filters': {'keyword': None, 'brand': 'Samsung', 'category': 'phones', 'min_price': None, 'max_price': Decimal('50000'), 'color': None, 'size': None, 'attributes': [{'name': 'RAM', 'value': '8GB'}], 'in_stock_only': True, 'sort_by': None}, 'product_names': [], 'clarification_question': None}


from app.config.database import SessionLocal
from app.modules.search.products.indexing import generate_product_batch_embeddings, get_all_product_batches, get_products_for_indexing
# from app.modules.search.products.indexing import get_category_paths, get_products_for_indexing 

db = SessionLocal()

# try:
#     paths = get_category_paths(db)
#     print(paths)
# finally:
#     db.close()




# products = get_products_for_indexing(db)

# print("First batch:", len(products))
# print("First ID:", products[0].id if products else None)
# print("Last ID:", products[-1].id if products else None)
# First batch: 50
# First ID: 322
# Last ID: 371


# for batch_number, products in enumerate(
#     get_all_product_batches(db),
#     start=1,
# ):
#     print(
#         f"Batch {batch_number}: "
#         f"{len(products)} products, "
#         f"IDs {products[0].id} - {products[-1].id}"
#     )

#     Batch 1: 50 products, IDs 322 - 371
# Batch 2: 50 products, IDs 372 - 421



products = get_products_for_indexing(db, batch_size=3)

embeddings = generate_product_batch_embeddings(products)

print("Products:", len(products))
print("Embeddings:", len(embeddings))
print("Vector dimensions:", len(embeddings[0]))


# Products: 3
# Embeddings: 3
# Vector dimensions: 384