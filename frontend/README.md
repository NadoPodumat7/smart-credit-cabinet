# Frontend

Кабинет клиента и кабинет сотрудника. Владелец — Frontend & UX. План работ — `docs/frontend-plan.md`.

Стек: React 19, TypeScript, Vite, Ant Design 5, TanStack Query, React Router 7, axios. Клиент API будет генерироваться из `backend/openapi.yaml` (orval).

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

## Структура `src/`

| Каталог | Что внутри |
|---|---|
| `app/` | Провайдеры, роутер, тема |
| `api/` | HTTP-клиент, ошибки problem+json, QueryClient; позже — сгенерированный клиент |
| `copy/` | `t(key)` поверх `copy/ru.json` из корня репозитория; если текста нет, выводит ключ |
| `shared/` | Сессия и проверка ролей, layouts, общие страницы и компоненты |
| `client/` | Кабинет клиента |
| `bank/` | Кабинет сотрудника |

## Роуты

| Роут | Экран | Роли |
|---|---|---|
| `/login` | Демо-вход с выбором роли | все |
| `/` | Мастер «Что нужно бизнесу?» | CLIENT |
| `/products` | Каталог с калькулятором | CLIENT |
| `/applications`, `/applications/new`, `/applications/:id/edit`, `/applications/:id` | Заявки, анкета, трекер | CLIENT |
| `/bank/queue`, `/bank/applications/:id` | Очередь и карточка заявки | UNDERWRITER, ADMIN |
| `/bank/admin/policy` | Пороги политики | ADMIN |

Вход пока заглушка: роль хранится в `localStorage`. Когда Platform поднимет Keycloak или JWT, роль и организация будут приходить из `GET /me`.

Когда появится `package-lock.json`, CI сам включит сборку фронта (`npm ci`, `npm run lint`, `npm run build`).
В compose фронт собирается `frontend/Dockerfile` (контекст — корень репозитория, ради `copy/`) и раздаётся nginx на http://localhost:3000. `frontend/nginx.conf` проксирует `/api/*` в сервис api со снятием префикса, как Vite в dev, и не буферизует SSE.
