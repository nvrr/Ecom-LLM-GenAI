from app.core.elasticsearch import get_elasticsearch_client
from app.modules.search.products.search import search_products_vector


def test_product_vector():
    client = get_elasticsearch_client()

    results = search_products_vector(
        client=client,
        query="phone with excellent photography",
        size=5,
    )

    for result in results:
        print(
            result["product_id"],
            result["score"],
            result["document"]["name"],
        )


if __name__ == "__main__":
    test_product_vector()



# python -m tests.test_product_vector

# 326 0.75698286 Pixel 10
# 336 0.74470025 Pixel 10 Edition 2
# 330 0.7427099 Phone 3
# 346 0.74074405 Pixel 10 Edition 3
# 329 0.73927903 Edge 60








