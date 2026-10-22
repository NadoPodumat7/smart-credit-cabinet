import { Grid, Layout, Menu } from 'antd'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Logo } from './Logo'
import { UserMenu } from './UserMenu'

const items = [
  { key: '/', label: 'Подобрать кредит' },
  { key: '/products', label: 'Продукты' },
  { key: '/applications', label: 'Мои заявки' },
]

function selectedKey(pathname: string) {
  if (pathname.startsWith('/applications')) return '/applications'
  if (pathname.startsWith('/products')) return '/products'
  return '/'
}

/** Кабинет клиента: верхнее меню, контент по центру — путь линейный, отвлекать нечем */
export function ClientLayout() {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const screens = Grid.useBreakpoint()

  return (
    <Layout style={{ minHeight: '100%' }}>
      <Layout.Header
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 24,
          borderBottom: '1px solid #e6e8eb',
          position: 'sticky',
          top: 0,
          zIndex: 10,
        }}
      >
        <Logo to="/" />
        <Menu
          mode="horizontal"
          selectedKeys={[selectedKey(pathname)]}
          items={items}
          onClick={({ key }) => navigate(key)}
          style={{ flex: 1, minWidth: 0, borderBottom: 'none' }}
        />
        <UserMenu />
      </Layout.Header>
      <Layout.Content style={{ padding: screens.md ? '32px 24px' : '16px' }}>
        <div style={{ maxWidth: 1040, margin: '0 auto' }}>
          <Outlet />
        </div>
      </Layout.Content>
      <Layout.Footer style={{ textAlign: 'center', color: '#6b7785' }}>
        Прототип для Альфа-Хакатона 2026. Все данные синтетические.
      </Layout.Footer>
    </Layout>
  )
}
