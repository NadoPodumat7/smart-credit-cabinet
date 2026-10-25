import { Button, Result } from 'antd'
import { isRouteErrorResponse, useNavigate, useRouteError } from 'react-router-dom'
import { homePath } from '@/shared/auth/session'
import { useAuth } from '@/shared/auth/useAuth'

function HomeButton() {
  const navigate = useNavigate()
  const { session } = useAuth()
  return (
    <Button type="primary" onClick={() => navigate(session ? homePath(session.me.role) : '/login')}>
      На главную
    </Button>
  )
}

export function NotFoundPage() {
  return <Result status="404" title="Такой страницы нет" subTitle="Возможно, ссылка устарела." extra={<HomeButton />} />
}

export function ForbiddenPage() {
  return (
    <Result
      status="403"
      title="Нет доступа"
      subTitle="Этот раздел доступен другой роли. Выйдите и войдите под нужной учёткой."
      extra={<HomeButton />}
    />
  )
}

/** errorElement роутера: ловит исключения рендера, чтобы вместо белого экрана было объяснение */
export function RouteErrorPage() {
  const error = useRouteError()
  if (isRouteErrorResponse(error) && error.status === 404) return <NotFoundPage />
  console.error(error)
  return (
    <Result
      status="500"
      title="Экран не открылся"
      subTitle="Обновите страницу. Если не поможет — сообщите нам, данные заявки сохранены."
      extra={
        <Button type="primary" onClick={() => window.location.reload()}>
          Обновить
        </Button>
      }
    />
  )
}
