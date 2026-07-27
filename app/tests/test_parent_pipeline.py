from pathlib import Path

from app.documents.pipelines.parent_pipeline import ParentPipeline
from dotenv import load_dotenv
load_dotenv()


def main():
    print("=" * 80)
    print("Starting Parent Pipeline Test")
    print("=" * 80)

    session_id = "test_file_meridian_test_1931"

    file_paths = [
        Path("app/tests/test_document/Meridian.pdf")
    ]

    query = "What was the traction in Q2"

    try:
        print(f"\nCreating ParentPipeline...")
        pipeline = ParentPipeline(session_id)
        print("ParentPipeline created successfully.")

        # -------------------------------------------------------
        # Uncomment if you want to ingest every time
        # -------------------------------------------------------
        print("\nStarting ingestion...")
        pipeline.ingest(file_paths)
        print("Ingestion completed.")
        # -------------------------------------------------------

        # print("\n" + "=" * 80)
        # print("Testing Retrieval")
        # print("=" * 80)

        # retrieved = pipeline.retrive(
        #     query=query,
        #     chunks_to_retrieve=5,
        #     pages_to_retrieve=2,
        # )

        # print("\nRetrieved Text")
        # print("-" * 80)
        # print(retrieved.text_chunk)

        # print("\nRetrieved Pages")
        # print("-" * 80)

        # if not retrieved.retrieved_pages:
        #     print("No pages retrieved.")
        # else:
        #     for i, page in enumerate(retrieved.retrieved_pages, start=1):
        #         print(f"\nResult #{i}")
        #         print(f"Score         : {page.score:.4f}")
        #         print(f"Document      : {page.document_name}")
        #         print(f"Page Number   : {page.page_number}")
        #         print(f"Image Path    : {page.image_path}")
        #         # print(f"Exists        : {page.image_path.exists()}")

        print("\n" + "=" * 80)
        print("Testing GPT Answer")
        print("=" * 80)

        answer = pipeline.ask(query)

        print("\nLLM Response")
        print("-" * 80)
        print(answer)

        print("\n" + "=" * 80)
        print("Pipeline Test Completed Successfully")
        print("=" * 80)

    except Exception as e:
        print("\n" + "=" * 80)
        print("Pipeline Test Failed")
        print("=" * 80)
        raise


if __name__ == "__main__":
    main()