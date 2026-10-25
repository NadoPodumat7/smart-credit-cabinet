import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { homePath, type Role } from './session'
import { useAuth } from './useAuth'

/** Пускает в ветку роутов только указанные роли. Окончательная проверка прав — на бэкенде. */
export function RequireRole({ roles }: { roles: Role[] }) {
  const { session } = useAuth()
  const { pathname } = useLocation()

  if (!session) return <Navigate to="/login" replace state={{ from: pathname }} />
  if (!roles.includes(session.me.role)) {
    // Главная чужого кабинета — не ошибка, просто ведём в свой
    return <Navigate to={pathname === '/' ? homePath(session.me.role) : '/403'} replace />
  }
  return <Outlet />
}
