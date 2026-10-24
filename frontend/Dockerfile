# Сборка SPA и раздача через nginx. Контекст сборки — корень репозитория:
# фронт импортирует тексты из copy/ru.json (алиас @copy → ../copy).
FROM node:22.20.0-alpine3.22 AS build

WORKDIR /srv/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY copy/ /srv/copy/
COPY frontend/ ./
RUN npm run build

FROM nginx:1.28.0-alpine3.21

COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /srv/frontend/dist /usr/share/nginx/html

EXPOSE 80
