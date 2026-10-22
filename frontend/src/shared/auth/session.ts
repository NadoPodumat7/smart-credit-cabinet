// Сессия-заглушка до Keycloak/JWT от Platform (пт). Потом сюда ляжет токен,
// а роль, организацию и имя будем брать из GET /me.

export type Role = 'CLIENT' | 'UNDERWRITER' | 'ADMIN'

export interface Session {
  role: Role
  displayName: string
  token?: string
}

const KEY = 'scc.session'

export function readSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as Session) : null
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
