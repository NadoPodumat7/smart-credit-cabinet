# Frontend

Кабинет клиента и кабинет сотрудника. Владелец — Frontend & UX.

Стек: React, TypeScript, Vite, Ant Design, TanStack Query, клиент из `backend/openapi.yaml`.

Когда появится `package-lock.json`, CI сам включит сборку фронта (`npm ci`, `npm run lint`, `npm run build`).
Сервис `frontend` в `docker-compose.yml` добавляет Platform после появления Dockerfile.
