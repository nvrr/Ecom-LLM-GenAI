from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config.database import SessionLocal
from app.modules.products.models import Product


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





with SessionLocal() as session:
    product = session.scalar(
        select(Product)
        .where(Product.id == 324)
        .options(
            selectinload(Product.variants),
            selectinload(Product.attributes),
            selectinload(Product.category),
        )
    )

    if product is None:
        print("Product not found")
    else:
        print("Product:", product.id, product.name)
        print("Brand:", product.brand)
        print("Status:", product.status)
        print("Deleted:", product.is_deleted)

        print("\nVariants:")
        for variant in product.variants:
            print({
                "price": variant.price,
                "color": variant.color,
                "stock": variant.stock,
                "reserved_stock": variant.reserved_stock,
            })

        print("\nAttributes:")
        for attribute in product.attributes:
            print({
                "name": attribute.attribute_name,
                "value": attribute.attribute_value,
            })