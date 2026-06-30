from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    qdrant_url: str = Field(default="http://localhost:6333", alias="QDRANT_URL")
    qdrant_collection: str = Field(default="medibot_chunks", alias="QDRANT_COLLECTION")
    sqlite_db_path: str = Field(default="./data/mediassist.db", alias="SQLITE_DB_PATH")
    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", alias="EMBEDDING_MODEL")
    sparse_model: str = Field(default="Qdrant/bm25", alias="SPARSE_MODEL")
    reranker_model: str = Field(default="cross-encoder/ms-marco-MiniLM-L-6-v2", alias="RERANKER_MODEL")
    app_secret: str = Field(default="change-this-local-dev-secret", alias="APP_SECRET")

    class Config:
        env_file = ".env"
        populate_by_name = True

settings = Settings()
