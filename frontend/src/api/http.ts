import axios, { type AxiosRequestConfig } from 'axios'
import { readSession } from '@/shared/auth/session'
import { toApiError, type ApiError } from './errors'

// Единственный HTTP-клиент, он же mutator для сгенерированных orval хуков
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

/** Mutator orval: сгенерированные хуки получают тело ответа, ошибки — ApiError */
export function apiRequest<T>(config: AxiosRequestConfig, options?: AxiosRequestConfig): Promise<T> {
  return http.request<T>({ ...config, ...options }).then(({ data }) => data)
}

// Типы, которые orval берёт из файла mutator'а. Тело любой ошибки приводит к ApiError interceptor,
// поэтому параметр с типом ответа из контракта не нужен, но orval его передаёт
// eslint-disable-next-line @typescript-eslint/no-unused-vars
export type ErrorType<_Error> = ApiError
export type BodyType<Body> = Body

/** Ключ идемпотентности для подачи, решения и подписания: один на одно действие пользователя. */
export function newIdempotencyKey() {
  return crypto.randomUUID()
}
