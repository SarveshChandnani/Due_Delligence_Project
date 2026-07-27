import requests
import numpy as np

url = "https://tapeless-defiance-muzzle.ngrok-free.dev/embed_query"

response = requests.post(
    url,
    json={
        "query": "What is the company's revenue?"
    }
)

payload = response.json()

embedding = np.asarray(
    payload["embedding"],
    dtype=np.float32,
)

print(type(embedding))
print(embedding.shape)
print(embedding.dtype)
print(embedding[:2])