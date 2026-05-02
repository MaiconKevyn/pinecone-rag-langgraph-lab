"""
Fargate worker entrypoint for the ingestion service.

Triggered by: SQS message published by functions/ingest_trigger/handler.py

Responsibilities (heavy processing — runs in ECS Fargate / AWS Batch):
  1. Read job message from SQS
  2. Download PDF from S3
  3. Run full pipeline: parse → chunk → embed → index → store
  4. Update IngestionJob status in DynamoDB (COMPLETED or FAILED)
  5. Delete processed message from SQS

Local dev: use scripts/ingest_local.py instead.
Phase 9: implement SQS polling loop and S3 download below.
"""
import json
import os
import tempfile
from pathlib import Path

import boto3

from services.ingestion.src.pipeline import run
from shared.clients.dynamodb_client import get_dynamodb_table
from shared.models.document import DocumentMetadata, DocumentType, ProcessingStatus

SQS_QUEUE_URL = os.environ.get("INGEST_QUEUE_URL", "")

s3_client = boto3.client("s3")
sqs_client = boto3.client("sqs")


def process_job(message_body: dict) -> None:
    """Processes a single ingestion job from an SQS message."""
    table = get_dynamodb_table()
    document_id = message_body["document_id"]
    tenant_id = message_body["tenant_id"]

    # Phase 9: implement below
    # 1. update job status → PROCESSING
    # 2. download PDF from S3 to tmp
    # 3. build DocumentMetadata from message
    # 4. call run(pdf_path, metadata)
    # 5. update job status → COMPLETED
    # 6. on exception: update job status → FAILED, store last_error
    raise NotImplementedError("Phase 9: implement S3 download and pipeline invocation")


def main() -> None:
    """SQS polling loop — runs until the container is stopped."""
    print(f"Fargate ingestion worker starting. Queue: {SQS_QUEUE_URL}")
    while True:
        response = sqs_client.receive_message(
            QueueUrl=SQS_QUEUE_URL,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,  # long polling
        )
        messages = response.get("Messages", [])
        if not messages:
            continue

        message = messages[0]
        receipt_handle = message["ReceiptHandle"]
        body = json.loads(message["Body"])

        try:
            process_job(body)
            sqs_client.delete_message(QueueUrl=SQS_QUEUE_URL, ReceiptHandle=receipt_handle)
        except Exception as exc:
            print(f"Job failed: {exc}")
            # message returns to queue after visibility timeout for retry


if __name__ == "__main__":
    main()
