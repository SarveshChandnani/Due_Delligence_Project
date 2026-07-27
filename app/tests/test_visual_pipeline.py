from pathlib import Path

from app.documents.pipelines.visual_pipeline import VisualPipeLine


def main():

    pipeline = VisualPipeLine(
        session_id="retrieval_test_9"
    )

    pipeline.ingest(
        [
            str(
                Path(
                    "app/tests/test_document/Meridian.pdf"
                )
            )
        ]
    )
    results = pipeline.retrieve("What was the traction in Q2")
    print(f"results: {results}")



if __name__ == "__main__":
    main()