from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config.settings import get_settings


@lru_cache(maxsize=1)
def get_product_embeddings() -> SentenceTransformer:
    """Load and reuse the product embedding model."""

    settings = get_settings()

    return SentenceTransformer(
        settings.PRODUCT_EMBEDDING_MODEL,
        device="cpu",
    )



def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate normalized embeddings for multiple products."""

    if not texts:
        return []

    model = get_product_embeddings()

    embeddings = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return embeddings.tolist()

def generate_embedding(text: str) -> list[float]:
    """Generate a normalized embedding for product search."""

    model = get_product_embeddings()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
    )

    return embedding.tolist()


def warmup_product_embeddings():
    """Initialize the product embedding model."""

    model = generate_embedding()
    model.encode("Initialize product embedding model")