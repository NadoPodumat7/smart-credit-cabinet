# Публичный стенд

Тот же `docker-compose.yml`, что и локально, плюс оверрайд [`docker-compose.stand.yml`](docker-compose.stand.yml) и Caddy с HTTPS.
Основной способ проверки — локальный запуск из корневого README; стенд — дополнительный (ТЗ, стр. 7).

```
Интернет ──443──► Caddy ──► frontend (nginx: SPA + /api) ──► api ──► postgres
                    └─/docs, /openapi.json──► api              worker ──► mocks
```

| Что | Снаружи | На ВМ |
|---|---|---|
| Кабинеты, `/api`, SSE | `https://<IP>.sslip.io` | — |
| Swagger кредитного API | `https://<IP>.sslip.io/docs` | `127.0.0.1:8000` |
| Моки и `/admin/chaos` | нет | `127.0.0.1:8090` |
| PostgreSQL | нет | `127.0.0.1:5433` |

Домен не нужен: `<IP>.sslip.io` резолвится в сам IP, Caddy получает на него сертификат Let's Encrypt.

## ВМ

Ubuntu 24.04 LTS, 2 vCPU, 4 ГБ RAM, диск 20 ГБ, **не прерываемая**, статический публичный IP.
Входящие порты: 22, 80 (выдача сертификата), 443. Порты 8000, 8090, 5433 не открывать.
В ВМ — SSH-ключ того, кто выкатывает.

## Выкатить или обновить

С ноутбука, из корня репозитория:

```bash
make deploy HOST=deploy@203.0.113.10
```

[`deploy.sh`](deploy.sh) по шагам:
1. ставит Docker и Compose из репозиториев Ubuntu, если их нет (зеркало Docker Hub — `mirror.gcr.io`);
2. копирует закоммиченный `HEAD` через `git archive` — доступ к GitHub на ВМ не нужен;
3. при первом запуске создаёт `~/stand.env` из `.env.example` со случайными `POSTGRES_PASSWORD` и `JWT_SECRET` — секреты живут только на ВМ;
4. собирает и поднимает стек с ожиданием healthcheck (первый раз — 5–10 минут) и проверяет вход по HTTPS.

Повторный запуск выкатывает новый коммит; база, учётки и сертификаты сохраняются. Другой коммит — `REF=v1.0-online make deploy HOST=…`.

## LLM-объяснение решения на стенде

Профиль `ai` (Ollama и модель с открытыми весами) на стенде выключен по умолчанию: ему нужно 8 ГБ RAM,
на 4 ГБ он не помещается рядом со стеком. На ВМ с 4 vCPU и 8 ГБ:

```bash
STAND_LLM=on REF=origin/main make deploy HOST=root@203.0.113.10    # STAND_LLM=off — выключить
```

Флаг сохраняется в `~/stand.env` (`COMPOSE_PROFILES=ai`), повторные `make deploy` и `make stand-reset` его помнят.
Модель (~2,5 ГБ) качается один раз. Без GPU ответ занимает до минуты: клиент видит решение сразу,
объяснение от модели появляется позже, до тех пор — текст из шаблонов. Чтобы очередь не стояла, пока воркер ждёт
модель, со `STAND_LLM=on` воркеров два, таймаут модели — 75 с (`LLM_TIMEOUT_SECONDS`).

## Хаос-режим и отладка на стенде

```bash
ssh deploy@203.0.113.10 'cd ~/smart-credit-cabinet && make chaos-bki-down'   # chaos-off — вернуть
ssh deploy@203.0.113.10 'cd ~/smart-credit-cabinet && sudo docker compose -f docker-compose.yml -f deploy/docker-compose.stand.yml logs -f --tail=100'
```

## Мониторинг на стенде

```bash
make deploy HOST=…   # затем на ВМ один раз:
ssh deploy@203.0.113.10 'cd ~/smart-credit-cabinet && sudo docker compose -f docker-compose.yml -f deploy/docker-compose.stand.yml --profile observability up -d --wait'
ssh -L 3001:127.0.0.1:3001 deploy@203.0.113.10   # Grafana — http://localhost:3001 на ноутбуке
```

Grafana и Prometheus на стенде слушают только localhost ВМ, наружу не открыты.

## Снять стенд

Стенд работает до подведения итогов (17.11.2026), при выходе в финал — до 29.11.2026. После этого сервер удаляется
в панели хостинга целиком, вместе с диском и IP-адресом: выключенный сервер продолжает тарифицироваться.
