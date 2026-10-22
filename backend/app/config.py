from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://credit:credit@localhost:5432/credit"
    mocks_url: str = "http://localhost:8090"
    log_level: str = "INFO"
    worker_poll_interval: float = 1.0

    # Вход: JWT внутри API (решение вместо Keycloak — docs/decisions.md).
    jwt_secret: str = "dev-only-secret-change-me-in-env-32b+"  # noqa: S105 — только для локального запуска
    jwt_ttl_seconds: int = 8 * 3600
    # Один пароль на все демо-учётки; сид хэширует его в users.password_hash.
    demo_password: str = "demo"  # noqa: S105 — синтетические демо-учётки

    # Внешние источники (моки): таймаут на запрос и число попыток.
    source_timeout_seconds: float = 5.0
    source_attempts: int = 3

    # Ключевая ставка, %: ставка = ключевая + спред продукта + премия за рейтинг.
    key_rate_pct: float = 16.5

    # Сроки, дни/минуты.
    offer_ttl_days: int = 5
    signing_ttl_days: int = 3
    info_request_due_days: int = 3
    draft_ttl_days: int = 30
    enrichment_retry_seconds: int = 30
    enrichment_max_wait_minutes: int = 30
    disbursement_retry_seconds: int = 30
    # SSE-соединение живёт столько, потом браузер переподключается по Last-Event-ID.
    sse_max_seconds: int = 300


settings = Settings()
