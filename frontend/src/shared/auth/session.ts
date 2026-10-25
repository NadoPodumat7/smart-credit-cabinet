// Сессия: JWT от POST /auth/login и профиль из GET /me (решение «JWT внутри API» — docs/backend-decisions.md).
// Права проверяет бэкенд; роль здесь нужна только чтобы выбрать кабинет и меню.

import type { Me, Token, UserRole } from '@/api/generated/model'

export type Role = UserRole

export interface Session {
  token: string
  /** Момент истечения токена, мс с эпохи */
  expiresAt: number
  me: Me
}

const KEY = 'scc.session'

export function sessionFromToken(token: Token): Session {
  return { token: token.access_token, expiresAt: Date.now() + token.expires_in * 1000, me: token.me }
}

export function readSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY)
    const session = raw ? (JSON.parse(raw) as Partial<Session>) : null
    // Сессия старого формата (заглушка без токена) или просроченный токен — входим заново
    if (!session?.token || !session.me || !session.expiresAt || session.expiresAt <= Date.now()) return null
    return session as Session
  } catch {
    return null
  }
}

export function writeSession(session: Session) {
  try {
    localStorage.setItem(KEY, JSON.stringify(session))
  } catch {
    // Хранилище недоступно (приватный режим) — сессия живёт до перезагрузки
  }
}

export function clearSession() {
  try {
    localStorage.removeItem(KEY)
  } catch {
    // см. writeSession
  }
}

/** Принадлежит ли путь кабинету роли — чтобы после входа вернуть пользователя туда, откуда его выкинуло */
export function isOwnArea(role: Role, path: string) {
  const isBank = path === '/bank' || path.startsWith('/bank/')
  if (role === 'CLIENT') return !isBank
  if (role === 'UNDERWRITER') return isBank && !path.startsWith('/bank/admin')
  return isBank
}

/** Куда вести пользователя после входа */
export function homePath(role: Role) {
  switch (role) {
    case 'CLIENT':
      return '/'
    case 'UNDERWRITER':
      return '/bank/queue'
    case 'ADMIN':
      return '/bank/admin/policy'
  }
}
