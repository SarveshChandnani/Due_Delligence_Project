from qdrant_client import QdrantClient

client = QdrantClient(
    path="app/documents/storage/qdrant"
)

results = client.scroll(
    collection_name="meridian_test_1_visual",
    limit=2,
    with_payload=True,
    with_vectors=False,
)

for point in results[0]:
    print(point.id)
    print(point.payload)

