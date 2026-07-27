# from pathlib import Path

# from app.documents.ingestion.models import RenderedPage
# from app.documents.visual.colwen2_embedder import ColQwen2Embedder

# # -------------------------
# # Create RenderedPage objects
# # -------------------------

# pages = [
#     RenderedPage(
#         page_number=1,
#         image_path=Path("app/tests/test_output/zepto_collection/page_1.png"),
#         width=2480,
#         height=3508,
#         dpi=300,
#     ),
#     RenderedPage(
#         page_number=2,
#         image_path=Path("app/tests/test_output/zepto_collection/page_2.png"),
#         width=2480,
#         height=3508,
#         dpi=300,
#     ),
# ]

# # -------------------------
# # Load model
# # -------------------------

# embedder = ColQwen2Embedder()

# # -------------------------
# # Generate embeddings
# # -------------------------

# results = embedder.embed_batch(pages)
# print(f"results:{results}")

# # -------------------------
# # Inspect output
# # -------------------------

# for result in results:

#     print("=" * 80)

#     print(f"Page Number : {result.page_number}")

#     print(f"Image Path  : {result.image_path}")

#     print(f"Embedding Type : {type(result.embeddings)}")

#     print(f"Embedding Shape: {result.embeddings.shape}")

#     print(result.embeddings[:5])
# import requests
# import numpy as np

# url = "https://tapeless-defiance-muzzle.ngrok-free.dev/embed"

# files = [
#     (
#         "files",
#         (
#             "page1.png",
#             open("app/tests/test_output/zepto_collection/page_1.png", "rb"),
#             "image/png"
#         )
#     )
# ]

# response = requests.post(
#     url,
#     files=files
# )

# print(response.status_code)
# print(len(response.json()["embeddings"][0]))

# embedding = np.array(
#     response.json()["embeddings"][0],
#     dtype=np.float32
# )

# print(embedding.shape)
# print(embedding.dtype)


from pathlib import Path

from app.documents.ingestion.models import RenderedPage
from app.documents.visual.remote_colqwen2_embedder import RemoteColQwenEmbedder


def main():

    embedder = RemoteColQwenEmbedder(
        url="https://tapeless-defiance-muzzle.ngrok-free.dev"
    )

    rendered_pages = [
        RenderedPage(
            page_id=1,
            image_path=Path(
                "app/tests/test_output/zepto_collection/page_1.png"
            ),
        )
    ]

    visual_embeddings = embedder.embed_batch(rendered_pages)

    print("=" * 60)
    print("Number of pages:", len(visual_embeddings))
    print("=" * 60)

    embedding = visual_embeddings[0]

    print("Page ID:", embedding.page_id)
    print("Type:", type(embedding.embeddings))
    print("Shape:", embedding.embeddings.shape)
    print("Dtype:", embedding.embeddings.dtype)

    print("\nFirst Token:")
    print(embedding.embeddings[0][:10])


if __name__ == "__main__":
    main()