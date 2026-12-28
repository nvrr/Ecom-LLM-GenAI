





from decimal import Decimal

from app.config.database import SessionLocal
from app.modules.search.products.search import hydrate_products

ranked_results = [
    {"product_id": 322, "score": 0.032},
    {"product_id": 342, "score": 0.031},
    {"product_id": 332, "score": 0.030},
    {"product_id": 323, "score": 0.029},
    {"product_id": 330, "score": 0.028},
]

def test_combined_product_filters():
    with SessionLocal() as db:
        results = hydrate_products(
            session=db,
            ranked_results=ranked_results,
            category_id=4,
            brand="Apple",
            max_price=Decimal("50000"),
            variant_filters={
                "color": "Black",
            },
            attribute_filters={
                "RAM": "12GB",
            },
        )

        for result in results:
            product = result["product"]
            print(product.id, product.name, result["score"])

        assert [r["product"].id for r in results] == [332]

def test_variant_conditions_match_same_variant():
    with SessionLocal() as db:
        results = hydrate_products(
            session=db,
            ranked_results=ranked_results,
            brand="Apple",
            min_price=Decimal("900"),
            max_price=Decimal("1000"),
            variant_filters={
                "color": "Black",
            },
            attribute_filters={
                "RAM": "12GB",
            },
        )

        assert results == []

def test_multiple_attributes():
    with SessionLocal() as db:
        results = hydrate_products(
            session=db,
            ranked_results=ranked_results,
            category_id=4,
            attribute_filters={
                "RAM": "12GB",
                "Storage": "256GB",
            },
        )

        product_ids = [r["product"].id for r in results]

        print("Matching product IDs:", product_ids)

        assert product_ids == [332, 323]

if __name__ == "__main__":
    test_combined_product_filters()
    test_variant_conditions_match_same_variant()
    test_multiple_attributes()

    print("All hydration tests passed.")


#  o/p:
# 332 iPhone 17 Edition 2 0.03
# Matching product IDs: [332, 323]
# All hydration tests passed.   


















# from decimal import Decimal

# from app.config.database import SessionLocal
# from app.modules.search.products.search import hydrate_products


# def test_product_hydration():
#     ranked_results = [
#         {"product_id": 322, "score": 0.032},
#         {"product_id": 342, "score": 0.031},
#         {"product_id": 332, "score": 0.030},
#         {"product_id": 323, "score": 0.029},
#         {"product_id": 330, "score": 0.028},
#     ]

#     with SessionLocal() as db:
#         # results = hydrate_products(db, ranked_results,max_price=Decimal("50000") )

#         # for result in results:
#                 #     product = result["product"]
        
#                 #     print(
#                 #         product.id,
#                 #         product.name,
#                 #         result["score"],
#                 #         product.status,
#                 #     )

#         # results = hydrate_products(
#         #             db=db,
#         #             ranked_results=ranked_results,
#         #             category_id=2,
#         #             brand="Samsung",
#         #             max_price=Decimal("90000"),
#         #             # variant_filters={"color": "Black",
#         #             #     },
#         #             attribute_filters={
#         #                 "RAM": "8GB",
#         #                 "Storage": "256GB",
#         #                 },
#         #             )




#         results = hydrate_products(
#             db=db,
#             ranked_results=ranked_results,
#         )

#         for result in results:
#             product = result["product"]

#             print(f"\nProduct: {product.id} - {product.name}")
#             print(f"Brand: {product.brand}")
#             print(f"Category ID: {product.category_id}")

#             print("Variants:")
#             for variant in product.variants:
#                 print(
#                     variant.color,
#                     variant.size,
#                     variant.price,
#                     variant.stock,
#                     variant.reserved_stock,
#                 )

#             print("Attributes:")
#             for attribute in product.attributes:
#                 print(
#                     attribute.attribute_name,
#                     attribute.attribute_value,
#                 )




        


# if __name__ == "__main__":
#     test_product_hydration()

# Galaxy S25 navy 80000 ram 16gb 512gb

# # python -m tests.test_product_hydration
# # 332 iPhone 17 Edition 2 0.03 active



# # 2 test

# # Product: 322 - iPhone 17
# # Brand: Apple
# # Category ID: 4
# # Variants:
# # Black None 79999.00 4 0
# # White None 79999.00 5 0
# # Attributes:
# # Network 5G
# # RAM 8GB
# # Storage 128GB

# # Product: 342 - iPhone 17 Edition 3
# # Brand: Apple
# # Category ID: 4
# # Variants:
# # Black None 81999.00 5 0
# # White None 81999.00 5 0
# # Attributes:
# # Network 5G
# # RAM 16GB
# # Storage 512GB

# # Product: 332 - iPhone 17 Edition 2
# # Brand: Apple
# # Category ID: 4
# # Variants:
# # Black None 500.00 13 0
# # White None 1000.00 3 0
# # Attributes:
# # Network 5G
# # RAM 12GB
# # Storage 256GB

# # Product: 323 - iPhone 17 Pro
# # Brand: Apple
# # Category ID: 4
# # Variants:
# # Black Titanium None 134900.00 6 0
# # Natural Titanium None 134900.00 6 0
# # Attributes:
# # Network 5G
# # RAM 12GB
# # Storage 256GB

# # Product: 330 - Phone 3
# # Brand: Nothing
# # Category ID: 3
# # Variants:
# # Black None 59999.00 13 0
# # White None 59999.00 13 0
# # Attributes:
# # Network 5G
# # RAM 16GB
# # Storage 512GB






