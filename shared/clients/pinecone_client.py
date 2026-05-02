from pinecone import Pinecone
from shared.config.settings import settings

_client: Pinecone | None = None


def get_pinecone_client() -> Pinecone:
    global _client
    if not settings.pinecone_api_key:
        raise RuntimeError("PINECONE_API_KEY is required to create a Pinecone client")
    if _client is None:
        _client = Pinecone(api_key=settings.pinecone_api_key)
    return _client


def get_index():
    return get_pinecone_client().Index(settings.pinecone_index_name)


def namespace_for_tenant(tenant_id: str) -> str:
    return f"tenant_{tenant_id}"
