import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  getGetApplicationHistoryQueryKey,
  getGetApplicationQueryKey,
  getListMyApplicationsQueryKey,
} from './generated/endpoints/applications/applications'
import type { Application } from './generated/model'
import type { ApiError } from './errors'
import { newIdempotencyKey } from './http'

/** Заголовки команды: свой Idempotency-Key на каждое действие пользователя */
export function idempotent() {
  return { headers: { 'Idempotency-Key': newIdempotencyKey() } }
}

/**
 * Команда над заявкой (подать, принять оферту, подписать…). Ответ — заявка целиком:
 * кладём её в кэш сразу, не дожидаясь SSE. На 409 перечитываем заявку — кнопки
 * пересоберутся по свежим available_actions.
 */
export function useApplicationCommand<TVars>(
  id: string,
  command: (vars: TVars) => Promise<Application>,
  options?: { silent?: boolean },
) {
  const queryClient = useQueryClient()
  return useMutation<Application, ApiError, TVars>({
    mutationFn: command,
    meta: { silent: options?.silent },
    onSuccess: (application) => {
      queryClient.setQueryData(getGetApplicationQueryKey(id), application)
      void queryClient.invalidateQueries({ queryKey: getGetApplicationHistoryQueryKey(id) })
      void queryClient.invalidateQueries({ queryKey: getListMyApplicationsQueryKey() })
    },
    onError: (error) => {
      if (error.isConflict) void queryClient.invalidateQueries({ queryKey: getGetApplicationQueryKey(id) })
    },
  })
}
