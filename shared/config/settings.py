from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Pinecone
    pinecone_api_key: str | None = None
    pinecone_index_name: str = "payroll-rag-dev"

    # OpenAI
    openai_api_key: str | None = None
    embedding_model: str = "text-embedding-3-small"
    llm_model: str = "gpt-4o-mini"

    # DynamoDB
    dynamodb_table_name: str = "PayrollAgentState"
    dynamodb_endpoint_url: str | None = None  # None in production
    aws_region: str = "us-east-1"

    # S3
    s3_bucket_name: str = "payroll-rag-dev-documents"

    # App
    environment: str = "dev"
    log_level: str = "INFO"


settings = Settings()
