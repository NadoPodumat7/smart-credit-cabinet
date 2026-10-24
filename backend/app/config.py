from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://credit:credit@localhost:5432/credit"
    mocks_url: str = "http://localhost:8090"
    log_level: str = "INFO"
    # json — строка лога = JSON с correlation_id (app/logs.py); text — для локальной разработки.
    log_format: str = "json"
    worker_poll_interval: float = 1.0
    # Порт, на котором worker отдаёт метрики Prometheus (у api — GET /metrics).
    metrics_port: int = 9100

    # Вход: JWT внутри API (решение вместо Keycloak — docs/decisions.md).
    jwt_secret: str = "dev-only-secret-change-me-in-env-32b+"  # noqa: S105 — только для локального запуска
    jwt_ttl_seconds: int = 8 * 3600
    # Один пароль на все демо-учётки; сид хэширует его в users.password_hash.
    demo_password: str = "demo"  # noqa: S105 — синтетические демо-учётки

    # Внешние источники (моки): таймаут на запрос и число попыток.
    source_timeout_seconds: float = 5.0
    source_attempts: int = 3
    # Circuit breaker источника: столько сбоев подряд (каждый — после всех попыток) → пауза, секунды.
    # Пауза короче enrichment_retry_seconds: следующий повтор заявки уже идёт пробным запросом.
    source_breaker_failures: int = 3
    source_breaker_cooldown_seconds: float = 20.0
    # Кэш справочных ответов по ИНН (всё, кроме БКИ), секунды; 0 — выключен.
    source_cache_ttl_seconds: float = 300.0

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

    # Объяснение решения через LLM (профиль ai, Ollama). Пустой адрес — LLM выключена.
    llm_url: str = ""
    llm_model: str = "qwen3:4b-instruct-2507-q4_K_M"
    # На процессоре без видеокарты модель 4B отвечает за 10–20 секунд.
    llm_timeout_seconds: float = 25.0


settings = Settings()
