import os

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):

    # Database configuration
    database_host: str = os.getenv("DATABASE_HOST", "localhost")
    database_port: str = os.getenv("DATABASE_PORT", "5432")
    database_user: str = os.getenv("DATABASE_USER", "user")
    database_password: str = os.getenv("DATABASE_PASSWORD", "password")
    database_name: str = os.getenv("DATABASE_NAME", "chatdb")

    # LLM configuration
    llm_base_url: str = os.getenv("LLM_BASE_URL", "http://ollama:11434")
    routellm_url: str = os.getenv(
        "ROUTELLM_URL", "https://routellm.abacus.ai/v1/chat/completions"
    )
    api_key: str = os.getenv("API_KEY", "")

    # ChromaDB configuration
    chroma_db_path: str = os.getenv("CHROMA_DB_PATH", "app/chrome_langchain_db")

    # Data file paths
    example_data_path: str = os.getenv("EXAMPLE_DATA_PATH", "app/data/example_data.csv")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
