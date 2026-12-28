from app.core.elasticsearch import get_elasticsearch_client
from app.modules.search.products.search import search_products_hybrid


def test_product_hybrid():
    client = get_elasticsearch_client()

    results = search_products_hybrid(
        client=client,
        query="Apple iPhone",
        size=5,
    )

    for result in results:
        print(
            result["product_id"],
            result["score"],
            result["document"]["name"],
        )


if __name__ == "__main__":
    test_product_hybrid()




# python -m tests.test_product_hybrid
# D:\proj\ecom-ai-project\ecom-ai-backend\venv\Lib\site-packages\ranx\normalization\min_max_norm.py:44: NumbaTypeSafetyWarning: unsafe cast from uint64 to int64. Precision may be lost.
#   normalized_run[i] = _min_max_norm(run[q_ids[i]], invert)
# 322 0.032018442622950824 iPhone 17
# 342 0.03177805800756621 iPhone 17 Edition 3
# 332 0.031754032258064516 iPhone 17 Edition 2
# 323 0.016129032258064516 iPhone 17 Pro
# 330 0.015873015873015872 Phone 3



