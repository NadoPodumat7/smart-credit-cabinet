# Модель данных

<!-- Файл сгенерирован: cd backend && uv run python -m app.data_model. Руками не править. -->

Источник правды — ORM-модели [`backend/app/models.py`](../backend/app/models.py) и миграции Alembic
в `backend/migrations/versions` (тест сверяет их между собой).
PostgreSQL 16, JSONB для гибких полей.

```mermaid
erDiagram
  users ||--o{ applications : assignee_id
  users ||--o{ applications : created_by
  products ||--o{ applications : product_code
  applications ||--o{ decisions : application_id
  applications ||--o{ disbursements : application_id
  applications ||--o{ external_checks : application_id
  applications ||--o{ info_requests : application_id
  applications ||--o{ score_results : application_id
  applications ||--o{ status_history : application_id
  applications ||--o{ documents : application_id
  info_requests ||--o{ documents : info_request_id
  applications ||--o{ offers : application_id
  decisions ||--o{ offers : decision_id
  products ||--o{ offers : product_code
  applications ||--o{ contracts : application_id
  offers ||--o{ contracts : offer_id
  audit_log {
    bigint id PK
    datetime occurred_at
    string actor_type
    uuid actor_id
    string action
    string entity_type
    string entity_id
    jsonb before
    jsonb after
    string correlation_id
  }
  idempotency_records {
    bigint id PK
    uuid user_id
    string key
    string endpoint
    string request_hash
    integer response_status
    jsonb response_body
    datetime created_at
  }
  outbox_event {
    bigint id PK
    string event_type
    string aggregate_type
    string aggregate_id
    jsonb payload
    string correlation_id
    datetime created_at
    datetime available_at
    datetime processed_at
    integer attempts
    text last_error
  }
  policies {
    bigint id PK
    string version UK
    jsonb params
    text comment
    uuid created_by
    string created_by_name
    datetime created_at
  }
  products {
    uuid id PK
    string code UK
    string name
    text description
    integer min_amount_rub
    integer max_amount_rub
    integer min_term_months
    integer max_term_months
    integer min_business_age_months
    jsonb risk_params
    boolean is_active
    datetime created_at
    datetime updated_at
  }
  users {
    uuid id PK
    string login UK
    string full_name
    string role
    string org_inn
    boolean is_active
    string password_hash
    string org_role
    datetime created_at
    datetime updated_at
  }
  applications {
    uuid id PK
    string number UK
    string org_inn
    uuid created_by FK
    string status
    integer version
    string product_code FK
    integer amount_rub
    integer term_months
    string purpose
    string goal
    integer declared_monthly_revenue_rub
    integer current_loans_payment_rub
    jsonb collateral
    jsonb consents
    jsonb status_context
    datetime next_action_at
    uuid assignee_id FK
    datetime submitted_at
    datetime created_at
    datetime updated_at
  }
  decisions {
    uuid id PK
    uuid application_id FK
    string outcome
    string decided_by
    uuid author_id
    string author_name
    text comment
    jsonb reason_codes
    jsonb stop_factors
    string policy_version
    boolean is_recommendation
    text explanation
    datetime decided_at
  }
  disbursements {
    uuid id PK
    uuid application_id FK,UK
    string status
    integer attempts
    string loan_id
    integer amount_rub
    string account_mask
    text last_error
    datetime disbursed_at
  }
  external_checks {
    uuid id PK
    uuid application_id FK
    string source
    string status
    integer attempts
    integer latency_ms
    string circuit_breaker
    text error
    jsonb data
    datetime received_at
  }
  info_requests {
    uuid id PK
    uuid application_id FK
    string what
    string kind
    text comment
    string status
    string created_by_type
    uuid created_by_id
    string created_by_name
    datetime created_at
    datetime due_at
    text answer_text
    jsonb document_ids
    jsonb answer_data
    datetime answered_at
  }
  score_results {
    uuid id PK
    uuid application_id FK
    string model_version
    double score
    string grade
    double pd
    jsonb factors
    jsonb reason_codes
    boolean skipped
    jsonb features
    jsonb challenger
    datetime created_at
  }
  status_history {
    bigint id PK
    uuid application_id FK
    string from_status
    string to_status
    string actor_type
    uuid actor_id
    string actor_name
    string reason
    text comment
    string correlation_id
    datetime occurred_at
  }
  documents {
    uuid id PK
    uuid application_id FK
    uuid info_request_id FK
    string kind
    string filename
    string content_type
    integer size_bytes
    bytes content
    uuid uploaded_by
    datetime uploaded_at
    jsonb extracted_fields
  }
  offers {
    uuid id PK
    uuid application_id FK
    uuid decision_id FK
    string kind
    string product_code FK
    integer amount_rub
    integer term_months
    double rate_pct
    integer monthly_payment_rub
    integer overpayment_rub
    boolean umbrella_guarantee
    jsonb schedule
    string status
    datetime expires_at
  }
  contracts {
    uuid id PK
    uuid application_id FK,UK
    uuid offer_id FK
    string number UK
    string status
    string signing_code_hash
    datetime signing_code_expires_at
    datetime signed_at
    datetime created_at
  }
```

## Таблицы

| Таблица | Что хранит |
|---|---|
| `audit_log` | Аудит действий, пишется в транзакции изменения |
| `idempotency_records` | Ответы на команды с Idempotency-Key |
| `outbox_event` | Transactional outbox для воркера |
| `policies` | Версии кредитной политики: пороги и ставки (админка) |
| `products` | Каталог продуктов (risk/products.py) |
| `users` | Учётки: клиенты (руководитель, бухгалтер), андеррайтеры, админы |
| `applications` | Заявка: анкета, статус, версия, таймер |
| `decisions` | Решения AUTO/MANUAL и рекомендация движка |
| `disbursements` | Выдача через АБС |
| `external_checks` | Ответы внешних источников по заявке |
| `info_requests` | Дозапросы конвейера и андеррайтера |
| `score_results` | Скоринг: балл, рейтинг, PD, снапшот признаков |
| `status_history` | Журнал переходов state machine |
| `documents` | Загруженные документы |
| `offers` | Предложения: одобрение и контрпредложения |
| `contracts` | Договор и хэш кода подписания |
