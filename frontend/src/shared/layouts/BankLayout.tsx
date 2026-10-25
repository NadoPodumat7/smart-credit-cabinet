import { UnorderedListOutlined } from '@ant-design/icons'
import { Layout, Menu } from 'antd'
import { Outlet, useNavigate } from 'react-router-dom'
import { Logo } from './Logo'
import { UserMenu } from './UserMenu'

/** Кабинет сотрудника: боковое меню и широкий контент под таблицы и карточку заявки */
export function BankLayout() {
  const navigate = useNavigate()

  // Политику администратор меняет через API (TS-09, PUT /admin/policy) — экрана в MVP нет
  const items = [{ key: '/bank/queue', icon: <UnorderedListOutlined />, label: 'Очередь заявок' }]
  const selected = '/bank/queue'

  return (
    <Layout style={{ minHeight: '100%' }}>
      <Layout.Sider breakpoint="lg" collapsedWidth={0} width={232}>
        <div style={{ padding: '14px 20px' }}>
          <Logo to="/bank/queue" inverted />
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={items}
          onClick={({ key }) => navigate(key, { viewTransition: true })}
        />
      </Layout.Sider>
      <Layout>
        <Layout.Header
          className="chrome-header"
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
