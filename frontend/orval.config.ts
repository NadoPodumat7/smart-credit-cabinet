import { defineConfig } from 'orval'

// Типы и хуки React Query из контракта Backend Core: npm run api.
// Результат коммитим — сборка в Docker не видит backend/.
export default defineConfig({
  credit: {
    input: { target: '../backend/openapi.yaml' },
    output: {
      mode: 'tags-split',
      target: 'src/api/generated/endpoints',
      schemas: 'src/api/generated/model',
      client: 'react-query',
      httpClient: 'axios',
      clean: true,
      override: {
        // Вместо полного описания контракта в каждом файле
        header: () => ['Сгенерировано orval из backend/openapi.yaml. Не править: npm run api'],
        // Все запросы идут через наш axios: токен, X-Correlation-Id, ApiError
        mutator: { path: 'src/api/http.ts', name: 'apiRequest' },
      },
    },
  },
})
