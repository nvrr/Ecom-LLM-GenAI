from app.core.elasticsearch import get_elasticsearch_client
from app.modules.search.products.search import search_products_bm25


def test_product_bm25():
    client = get_elasticsearch_client()

    results = search_products_bm25(
        client=client,
        # query="Apple iPhone",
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
    test_product_bm25()


# query="Apple iPhone",
# python -m tests.test_product_bm25

# 322 10.352869 iPhone 17
# 323 9.175365 iPhone 17 Pro
# 330 8.282295 Phone 3
# 332 8.23836 iPhone 17 Edition 2
# 342 8.23836 iPhone 17 Edition 3


#  query="phone with excellent photography",
# phone with excellent photography
# 330 10.352869 Phone 3
# 322 8.282295 iPhone 17
# 340 8.23836 Phone 3 Edition 2
# 350 8.23836 Phone 3 Edition 3
# 323 7.340292 iPhone 17 Pro

    