import { SettingOutlined, UnorderedListOutlined } from '@ant-design/icons'
import { Layout, Menu } from 'antd'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '@/shared/auth/useAuth'
import { Logo } from './Logo'
import { UserMenu } from './UserMenu'

/** Кабинет сотрудника: боковое меню и широкий контент под таблицы и карточку заявки */
export function BankLayout() {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const { session } = useAuth()

  const items = [
    { key: '/bank/queue', icon: <UnorderedListOutlined />, label: 'Очередь заявок' },
    ...(session?.me.role === 'ADMIN'
      ? [{ key: '/bank/admin/policy', icon: <SettingOutlined />, label: 'Политика' }]
      : []),
  ]
  const selected = pathname.startsWith('/bank/admin') ? '/bank/admin/policy' : '/bank/queue'

  return (
    <Layout style={{ minHeight: '100%' }}>
      <Layout.Sider breakpoint="lg" collapsedWidth={0} width={232}>
        <div style={{ padding: '16px 20px' }}>
          <Logo to="/bank/queue" inverted />
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={items}
          onClick={({ key }) => navigate(key)}
        />
      </Layout.Sider>
      <Layout>
        <Layout.Header
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            borderBottom: '1px solid #e6e8eb',
          }}
        >
          <UserMenu />
        </Layout.Header>
        <Layout.Content style={{ padding: 24 }}>
          <Outlet />
        </Layout.Content>
      </Layout>
    </Layout>
  )
}
