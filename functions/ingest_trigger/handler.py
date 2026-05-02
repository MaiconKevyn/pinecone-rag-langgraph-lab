"""
Lambda function: ingest_trigger

Trigger: S3 ObjectCreated event (via EventBridge or S3 event notification → SQS)

Responsibilities (lightweight — no PDF parsing here):
  1. Extract tenant_id, employee_id, payroll_period from S3 object key
  2. Compute file hash for idempotency check
  3. Check DynamoDB: if file_hash already processed, skip
  4. Create IngestionJob in DynamoDB (status=PENDING)
  5. Publish job message to SQS for Fargate worker to consume

S3 key convention expected: <tenant_id>/<employee_id>/<payroll_period>/<filename>.pdf
  e.g. clt-1001/emp-1001/2025-03/payslip.pdf

Heavy processing (parse, chunk, embed, index) happens in services/ingestion/handler.py (Fargate).
"""
import hashlib
import json
import os
import urllib.parse

import boto3
from boto3.dynamodb.conditions import Attr, Key

from shared.clients.dynamodb_client import get_dynamodb_table
from shared.models.document import DocumentMetadata, DocumentType, ProcessingStatus, IngestionJob

SQS_QUEUE_URL = os.environ["INGEST_QUEUE_URL"]

s3_client = boto3.client("s3")
sqs_client = boto3.client("sqs")


def _parse_s3_key(key: str) -> tuple[str, str, str]:
    """
    Parses S3 key into (tenant_id, employee_id, payroll_period).
    Expected format: <tenant_id>/<employee_id>/<payroll_period>/<filename>.pdf
    """
    parts = key.split("/")
    if len(parts) < 4:
        raise ValueError(
            f"S3 key '{key}' does not match expected pattern: "
            "<tenant_id>/<employee_id>/<payroll_period>/<filename>.pdf"
        )
    return parts[0], parts[1], parts[2]


def _compute_s3_file_hash(bucket: str, key: str) -> str:
    """Downloads file from S3 and returns SHA256 hash."""
    response = s3_client.get_object(Bucket=bucket, Key=key)
    content = response["Body"].read()
    return hashlib.sha256(content).hexdigest()


def _is_already_processed(file_hash: str, tenant_id: str) -> bool:
    """Returns True if this file_hash was already successfully processed for this tenant."""
    table = get_dynamodb_table()
    response = table.query(
        IndexName="file_hash-index",
        KeyConditionExpression=Key("file_hash").eq(file_hash) & Key("tenant_id").eq(tenant_id),
        FilterExpression=Attr("status").eq(ProcessingStatus.COMPLETED.value),
    )
    return response.get("Count", 0) > 0


def lambda_handler(event: dict, context) -> dict:
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        tenant_id, employee_id, payroll_period = _parse_s3_key(key)
        file_hash = _compute_s3_file_hash(bucket, key)

        if _is_already_processed(file_hash, tenant_id):
            print(f"Skipping {key}: file_hash {file_hash[:12]} already processed")
            continue

        metadata = DocumentMetadata(
            tenant_id=tenant_id,
            employee_id=employee_id,
            payroll_period=payroll_period,
            document_type=DocumentType.PAYSLIP,
            source_uri=f"s3://{bucket}/{key}",
            file_hash=file_hash,
        )

        job = IngestionJob(
            tenant_id=tenant_id,
            document_id=metadata.document_id,
        )

        table = get_dynamodb_table()
        table.put_item(Item=metadata.as_dynamodb_item())
        table.put_item(Item=job.as_dynamodb_item())

        message_kwargs = {
            "QueueUrl": SQS_QUEUE_URL,
            "MessageBody": json.dumps({
                "job_id": job.job_id,
                "document_id": metadata.document_id,
                "tenant_id": tenant_id,
                "employee_id": employee_id,
                "payroll_period": payroll_period,
                "s3_bucket": bucket,
                "s3_key": key,
                "file_hash": file_hash,
            }),
        }
        if SQS_QUEUE_URL.endswith(".fifo"):
            message_kwargs["MessageGroupId"] = tenant_id

        sqs_client.send_message(**message_kwargs)

        print(f"Job {job.job_id} dispatched for {key}")

    return {"statusCode": 200}
