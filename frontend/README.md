# Frontend

Кабинет клиента и кабинет сотрудника. Владелец — Frontend & UX. План работ — `docs/frontend-plan.md`.
Что можно и что нельзя менять в дизайне — [`DESIGN_RULES.md`](DESIGN_RULES.md).

Стек: React 19, TypeScript, Vite, Ant Design 5, TanStack Query, React Router 7, axios. Типы и хуки React Query генерируются из `backend/openapi.yaml` (orval).

## Запуск

Нужен Node.js 22 LTS.

```bash
cd frontend
npm install        # первый раз; дальше npm ci
npm run dev        # http://localhost:5173
```

В dev Vite проксирует `/api/*` на `http://localhost:8000` (префикс `/api` снимается). Другой адрес API — переменная `API_PROXY_TARGET`.

| Команда | Что делает |
|---|---|
| `npm run dev` | Dev-сервер с hot reload |
| `npm run build` | Проверка типов и сборка в `dist/` |
| `npm run lint` | ESLint |
| `npm run typecheck` | Только проверка типов |
| `npm run api` | Перегенерировать `src/api/generated/` из `backend/openapi.yaml` |

## Структура `src/`

| Каталог | Что внутри |
|---|---|
| `app/` | Провайдеры, роутер, тема |
| `api/` | HTTP-клиент, ошибки problem+json, QueryClient, поток событий заявки (SSE); `generated/` — клиент из OpenAPI, руками не правим |
| `copy/` | `t(key)` поверх `copy/ru.json` из корня репозитория; если текста нет, выводит ключ |
| `shared/` | Сессия и проверка ролей, layouts, общие страницы и компоненты |
| `client/` | Кабинет клиента |
| `bank/` | Кабинет сотрудника |

## Роуты

| Роут | Экран | Роли |
|---|---|---|
| `/login` | Вход по логину и паролю, подсказки демо-учёток | все |
| `/` | Мастер «Что нужно бизнесу?» | CLIENT |
| `/applications`, `/applications/new`, `/applications/:id/edit`, `/applications/:id` | Заявки, анкета, трекер | CLIENT |
| `/bank/queue`, `/bank/applications/:id` | Очередь и досье андеррайтера: анкета, 8 источников, скоринг с вкладом факторов, рекомендация движка, решение и дозапрос | UNDERWRITER, ADMIN |

Продукт клиент выбирает в мастере и карточками в анкете, отдельного каталога нет (`/products` ведёт в мастер). Кредитную политику администратор меняет через API — `GET`/`PUT /admin/policy` (TS-09); экрана политики в MVP нет.

Вход — `POST /auth/login`: JWT и профиль `me` (роль, роль в организации, компания) хранятся в `localStorage` до истечения токена. После перезагрузки профиль обновляется из `GET /me`; на 401 сессия сбрасывается и открывается `/login`.

Клиент API: после изменения контракта — `npm run api`, результат коммитим (сборка в Docker не видит `backend/`). Все запросы идут через `apiRequest` из `src/api/http.ts`, ошибки приходят как `ApiError`, тексты — `copy/ru.json → errors.{code}`.

Статус заявки обновляется через SSE `GET /applications/{id}/events?access_token=…` (`useLiveApplication`); если поток недоступен — опрос раз в 10 с. После решения заявка перечитывается ещё до 35 с, пока не придёт LLM-объяснение.

CI собирает фронт: `npm ci`, `npm run lint`, `npm run build`.
В compose фронт собирается `frontend/Dockerfile` (контекст — корень репозитория, ради `copy/`) и раздаётся nginx на http://localhost:3000. `frontend/nginx.conf` проксирует `/api/*` в сервис api со снятием префикса, как Vite в dev, и не буферизует SSE.
