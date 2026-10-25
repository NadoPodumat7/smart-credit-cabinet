import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useGetMe } from '@/api/generated/endpoints/me/me'
import { AuthContext } from './AuthContext'
import { clearSession, readSession, writeSession, type Session } from './session'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [session, setSession] = useState<Session | null>(() => readSession())

  // После перезагрузки проверяем токен и обновляем профиль; 401 разлогинит через queryClient
  const { data: me } = useGetMe({
    query: { enabled: Boolean(session), staleTime: Infinity, meta: { silent: true } },
  })

  const signIn = useCallback(
    (next: Session) => {
      // Данные прошлой учётки (заявки другой организации) не должны мелькнуть новой
      queryClient.clear()
      writeSession(next)
      setSession(next)
    },
    [queryClient],
  )

  const signOut = useCallback(() => {
    clearSession()
    setSession(null)
    queryClient.clear()
  }, [queryClient])

  const value = useMemo(() => {
    const current = session && me ? { ...session, me } : session
    return { session: current, signIn, signOut }
  }, [session, me, signIn, signOut])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
