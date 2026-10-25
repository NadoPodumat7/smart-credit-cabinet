import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { notifyError } from '@/shared/feedback'
import { clearSession } from '@/shared/auth/session'
import { describeError, toApiError } from './errors'

declare module '@tanstack/react-query' {
  interface Register {
    defaultError: import('./errors').ApiError
    // meta.silent — экран сам показывает ошибку (например, 422 в форме)
    queryMeta: { silent?: boolean }
    mutationMeta: { silent?: boolean }
  }
}

function handleError(error: unknown, silent?: boolean) {
  const apiError = toApiError(error)
  // Неверный пароль — тоже 401, но это ошибка формы входа, а не истёкшая сессия
  if (apiError.status === 401 && apiError.code !== 'INVALID_CREDENTIALS') {
    clearSession()
    window.location.assign('/login')
    return
  }
  if (silent || apiError.isValidation) return
  const { title, description } = describeError(apiError)
  notifyError(title, description)
}

export const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => handleError(error, query.meta?.silent),
  }),
  mutationCache: new MutationCache({
    onError: (error, _vars, _ctx, mutation) => handleError(error, mutation.meta?.silent),
  }),
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      refetchOnWindowFocus: false,
      // Повторяем только сетевые сбои и 5xx, ошибки клиента не повторяем
      retry: (count, error) => count < 2 && (error.isNetwork || error.status >= 500),
    },
  },
})
