import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  getGetApplicationHistoryQueryKey,
  getGetApplicationQueryKey,
  useGetApplication,
} from './generated/endpoints/applications/applications'
import type { Application, StatusChangedEvent } from './generated/model'
import { http } from './http'
import { readSession } from '@/shared/auth/session'

// Без SSE (прокси режет поток, токен истёк) статус узнаём опросом
const FALLBACK_POLL_MS = 10_000
// LLM-объяснение дописывается после решения без смены статуса: перечитываем заявку,
// пока оно не придёт, но не дольше таймаута LLM на бэкенде (25 с) с запасом
const EXPLANATION_POLL_MS = 3_000
const EXPLANATION_WAIT_MS = 35_000

/**
 * Поток событий заявки (SSE): на каждое `application.status_changed` вызывает onEvent.
 * EventSource не умеет заголовок Authorization — токен идёт в ?access_token=, переподключение
 * и Last-Event-ID браузер делает сам. Возвращает, живо ли соединение.
 */
export function useApplicationEvents(id: string | undefined, onEvent: (event: StatusChangedEvent) => void) {
  const [live, setLive] = useState(false)
  // Свежий обработчик без переподключения потока при каждом рендере
  const handler = useRef(onEvent)
  useEffect(() => {
    handler.current = onEvent
  })

  useEffect(() => {
    const token = readSession()?.token
    if (!id || !token || typeof EventSource === 'undefined') return

    const base = http.defaults.baseURL ?? '/api'
    const source = new EventSource(`${base}/applications/${id}/events?access_token=${encodeURIComponent(token)}`)
    source.onopen = () => setLive(true)
    // CONNECTING — браузер переподключится сам; CLOSED — сервер отказал (401, 404), дальше только опрос
    source.onerror = () => setLive(false)
    source.addEventListener('application.status_changed', (message) => {
      try {
        handler.current(JSON.parse((message as MessageEvent<string>).data) as StatusChangedEvent)
      } catch {
        // Битое событие не роняет экран: статус всё равно придёт с опросом
      }
    })

    return () => {
      source.close()
      setLive(false)
    }
  }, [id])

  return live
}

function waitsForExplanation(application: Application | undefined) {
  const decision = application?.decision
  if (!decision || decision.explanation) return false
  return Date.now() - new Date(decision.decided_at).getTime() < EXPLANATION_WAIT_MS
}

/**
 * Заявка клиента, которая обновляется сама: SSE перечитывает её при смене статуса,
 * без SSE — опрос, после решения — дочитывание LLM-объяснения.
 */
export function useLiveApplication(id: string) {
  const queryClient = useQueryClient()

  const live = useApplicationEvents(id, () => {
    void queryClient.invalidateQueries({ queryKey: getGetApplicationQueryKey(id) })
    void queryClient.invalidateQueries({ queryKey: getGetApplicationHistoryQueryKey(id) })
  })

  const query = useGetApplication(id, {
    query: {
      refetchInterval: (q) => {
        if (waitsForExplanation(q.state.data)) return EXPLANATION_POLL_MS
        return live ? false : FALLBACK_POLL_MS
      },
    },
  })

  return { query, live }
}
