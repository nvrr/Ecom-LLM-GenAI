from functools import lru_cache

from elasticsearch import Elasticsearch

from app.config.settings import get_settings


@lru_cache
def get_elasticsearch_client() -> Elasticsearch:
    """Create and reuse the Elasticsearch client."""

    settings = get_settings()

    client_options = {
        "hosts": [settings.ELASTICSEARCH_URL],
        "request_timeout": 10,
    }

    if settings.ELASTICSEARCH_USERNAME and settings.ELASTICSEARCH_PASSWORD:
        client_options["basic_auth"] = (
            settings.ELASTICSEARCH_USERNAME,
            settings.ELASTICSEARCH_PASSWORD.get_secret_value(),
        )

    return Elasticsearch(**client_options)


def close_elasticsearch_client() -> None:
    """Close the Elasticsearch client connection."""

    if get_elasticsearch_client.cache_info().currsize:
        get_elasticsearch_client().close()
        get_elasticsearch_client.cache_clear()

        