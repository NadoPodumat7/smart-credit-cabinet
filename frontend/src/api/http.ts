import axios from 'axios'
import { readSession } from '@/shared/auth/session'
import { toApiError } from './errors'

// Единственный HTTP-клиент: его же подключим как mutator в orval
export const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  timeout: 15_000,
  headers: { Accept: 'application/json' },
})

http.interceptors.request.use((config) => {
  const session = readSession()
  if (session?.token) config.headers.Authorization = `Bearer ${session.token}`
  // Сквозной id запроса — бэкенд пишет его в логи и StatusHistory
  config.headers['X-Correlation-Id'] ??= crypto.randomUUID()
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(toApiError(error)),
)

/** Ключ идемпотентности для подачи, решения и подписания: один на одно действие пользователя. */
export function newIdempotencyKey() {
  return crypto.randomUUID()
}
