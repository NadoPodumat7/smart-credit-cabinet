#!/usr/bin/env bash
# Чистый стенд перед репетицией и показом: БД с нуля (учётки из сида) и демо-заявки scripts/demo_fill.py.
#   deploy/stand-reset.sh root@203.0.113.10     # или: make stand-reset HOST=root@203.0.113.10
# Стираются только данные приложения (том pgdata) и состояние хаоса в моках; код, секреты (~/stand.env)
# и сертификаты Caddy (тома caddy_*) остаются — повторный выпуск сертификата не нужен.
set -euo pipefail

TARGET=${1:?"Использование: deploy/stand-reset.sh <логин>@<IP ВМ>"}
HOST=${TARGET#*@}
SITE=${SITE_ADDRESS:-$HOST.sslip.io}
APP=smart-credit-cabinet
COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.stand.yml"

cd "$(git rev-parse --show-toplevel)"

echo "==> 1/2 Сброс данных на $HOST"
ssh -o ServerAliveInterval=30 "$TARGET" "cd ~/$APP && sudo $COMPOSE down && sudo docker volume rm ${APP}_pgdata && sudo $COMPOSE up -d --wait --wait-timeout 300"

echo "==> 2/2 Демо-заявки"
# Скрипт выполняется на ВМ против api на 127.0.0.1 — без зависимости от Python и TLS на ноутбуке
ssh "$TARGET" "python3 - http://127.0.0.1:8000" < scripts/demo_fill.py
echo "Готово: https://$SITE — client.green без заявок (для TS-01), у остальных — по заявке"
