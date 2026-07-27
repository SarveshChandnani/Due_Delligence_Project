from pathlib import Path

from app.documents.pipelines.text_pipeline import TextPipeline
from dotenv import load_dotenv
load_dotenv()


def main():
    print("=" * 80)
    print("TEXT PIPELINE HYBRID SEARCH TEST")
    print("=" * 80)

    session_id = "test_file_meridian_test_124"

    pipeline = TextPipeline(session_id=session_id)

    pdfs = [
        Path("app/tests/test_document/Meridian.pdf")
    ]

    # -------------------------------------------------------
    # Uncomment only if you want to ingest again.
    # If the collection is already indexed, leave commented.
    # -------------------------------------------------------
    print("\nStarting ingestion...")
    result = pipeline.ingest(pdfs)
    print(result)
    print("Ingestion completed.")
    # -------------------------------------------------------

    print("\nStorage Information")
    print("-" * 80)
    print(pipeline.get_storage_info())

    query = "What was the traction in Q2"

    print("\nQuery")
    print("-" * 80)
    print(query)

    print("\nRunning Hybrid Search...")
    print("-" * 80)

    result = pipeline.hybrid_search(
        query=query,
        k=5
    )

    print("\nRetrieved Context")
    print("=" * 80)
    print(result.context)
    print("=" * 80)

    print("\nContext Length:", len(result.context))

    pipeline.close()

    print("\nTest Completed Successfully")


if __name__ == "__main__":
    main()