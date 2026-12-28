from app.core.elasticsearch import get_elasticsearch_client

client = get_elasticsearch_client()

print("Elasticsearch connected:", client.ping())
print("Elasticsearch info:", client.info())




