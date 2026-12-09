from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Configuración leída de variables de entorno o del archivo .env de la raíz."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env", extra="ignore"
    )

    postgres_user: str = "tfm"
    postgres_password: str = ""
    postgres_db: str = "tfm"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Si se define, tiene prioridad sobre las variables POSTGRES_* (útil en tests).
    database_url: str | None = None

    # Inteligencia artificial. Si LLM_API_KEY está vacío se usa ANTHROPIC_API_KEY del entorno.
    llm_api_key: str = ""
    llm_model: str = ""

    # Embeddings locales (sin API). La columna de la base de datos es de 384 dimensiones:
    # si se cambia a un modelo con otra dimensión hay que cambiarla también.
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    upload_dir: Path = ROOT_DIR / "data" / "uploads"
    max_upload_mb: int = 20

    @property
    def llm_model_name(self) -> str:
        return self.llm_model or "claude-sonnet-5-5"

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
