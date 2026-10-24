#!/usr/bin/env bash
# Развёртывание публичного стенда с ноутбука на чистую ВМ Ubuntu 24.04:
#   deploy/deploy.sh deploy@203.0.113.10        # или: make deploy HOST=deploy@203.0.113.10
# Повторный запуск обновляет стенд до текущего коммита; данные БД и сертификаты сохраняются.
#
# На ВМ уходит закоммиченное состояние (git archive $REF), а не рабочая копия.
# Секреты (пароль БД, JWT_SECRET) генерируются на ВМ один раз и лежат только там: ~/stand.env.
# Переменные: REF — что выкатывать (по умолчанию HEAD), SITE_ADDRESS — адрес стенда (по умолчанию <IP>.sslip.io).
set -euo pipefail

TARGET=${1:?"Использование: deploy/deploy.sh <логин>@<IP ВМ>"}
HOST=${TARGET#*@}
SITE=${SITE_ADDRESS:-$HOST.sslip.io}
REF=${REF:-HEAD}
APP=smart-credit-cabinet
COMPOSE="docker compose -f docker-compose.yml -f deploy/docker-compose.stand.yml"

cd "$(git rev-parse --show-toplevel)"
ssh_vm() { ssh -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 "$TARGET" "$@"; }

if [ -n "$(git status --porcelain)" ]; then
	echo "Внимание: есть незакоммиченные изменения — на стенд уйдёт только $REF ($(git rev-parse --short "$REF"))."
fi

echo "==> 1/4 Docker на ВМ"
ssh_vm 'bash -s' <<'EOF'
set -euo pipefail
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
	sudo apt-get update -q
	sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq docker.io docker-compose-v2 docker-buildx make
	# Зеркало Docker Hub: из российских облаков Hub бывает недоступен, при сбое зеркала Docker идёт в Hub сам
	echo '{"registry-mirrors": ["https://mirror.gcr.io"]}' | sudo tee /etc/docker/daemon.json >/dev/null
	sudo systemctl restart docker
	sudo usermod -aG docker "$USER"
fi
command -v make >/dev/null || sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq make
sudo docker compose version
EOF

echo "==> 2/4 Код $(git rev-parse --short "$REF") на ВМ"
git archive --format=tar "$REF" | ssh_vm "set -e; rm -rf ~/$APP.new; mkdir ~/$APP.new; tar -x -C ~/$APP.new; rm -rf ~/$APP; mv ~/$APP.new ~/$APP"

echo "==> 3/4 Окружение стенда ($SITE)"
ssh_vm "SITE='$SITE' APP='$APP' bash -s" <<'EOF'
set -euo pipefail
cd ~/"$APP"
if [ ! -f ~/stand.env ]; then
	cp .env.example ~/stand.env
	sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 16)|" ~/stand.env
	sed -i "s|^JWT_SECRET=.*|JWT_SECRET=$(openssl rand -hex 32)|" ~/stand.env
	chmod 600 ~/stand.env
	echo "Создан ~/stand.env с новыми секретами"
fi
if grep -q '^SITE_ADDRESS=' ~/stand.env; then
	sed -i "s|^SITE_ADDRESS=.*|SITE_ADDRESS=$SITE|" ~/stand.env
else
	printf '\n# Адрес публичного стенда для Caddy\nSITE_ADDRESS=%s\n' "$SITE" >> ~/stand.env
fi
cp ~/stand.env .env
EOF

echo "==> 4/4 Сборка и запуск (первый раз на 2 vCPU — 5–10 минут)"
ssh_vm "cd ~/$APP && sudo $COMPOSE up -d --build --wait --wait-timeout 900 && sudo $COMPOSE ps --format '{{.Service}}: {{.Status}}'"

echo "==> Проверка https://$SITE"
for _ in $(seq 1 30); do
	if curl -fsS -o /dev/null "https://$SITE/healthz" 2>/dev/null; then
		curl -fsS "https://$SITE/api/auth/login" -H 'Content-Type: application/json' \
			-d '{"login":"client.green","password":"demo"}' -o /dev/null
		echo "Готово: https://$SITE — кабинеты, https://$SITE/docs — Swagger API"
		exit 0
	fi
	sleep 5 # сертификат Let's Encrypt выдаётся при первом запросе, до минуты
done
echo "Стенд не ответил по HTTPS за 2,5 минуты: проверьте, что в группе безопасности открыты порты 80 и 443," >&2
echo "и посмотрите логи: ssh $TARGET 'cd ~/$APP && sudo $COMPOSE logs caddy'" >&2
exit 1
