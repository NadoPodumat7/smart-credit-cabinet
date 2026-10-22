import { BankOutlined, SafetyCertificateOutlined, ShopOutlined } from '@ant-design/icons'
import { Alert, Card, Col, Row, Typography } from 'antd'
import type { ReactNode } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { brand } from '@/app/theme'
import { homePath, isOwnArea, type Role } from '@/shared/auth/session'
import { useAuth } from '@/shared/auth/useAuth'

interface DemoAccount {
  role: Role
  title: string
  displayName: string
  description: string
  icon: ReactNode
}

// Заглушка до Keycloak/JWT. Компании персон сюда не копируем: организацию клиента
// бэкенд определит по учётке, а ИНН живут только в data/personas.yaml.
const accounts: DemoAccount[] = [
  {
    role: 'CLIENT',
    title: 'Предприниматель',
    displayName: 'Клиент',
    description: 'Подобрать кредит, подать заявку и следить за ней',
    icon: <ShopOutlined />,
  },
  {
    role: 'UNDERWRITER',
    title: 'Андеррайтер',
    displayName: 'Андеррайтер',
    description: 'Очередь заявок, карточка, решение и дозапрос',
    icon: <BankOutlined />,
  },
  {
    role: 'ADMIN',
    title: 'Администратор',
    displayName: 'Администратор',
    description: 'Пороги и параметры кредитной политики',
    icon: <SafetyCertificateOutlined />,
  },
]

export function LoginPage() {
  const { session, signIn } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from

  if (session) return <Navigate to={homePath(session.role)} replace />

  return (
    <div style={{ minHeight: '100%', display: 'grid', placeItems: 'center', padding: 16 }}>
      <div style={{ width: '100%', maxWidth: 880 }}>
        <Typography.Title level={1} style={{ textAlign: 'center' }}>
          Умный кредитный кабинет
        </Typography.Title>
        <Typography.Paragraph type="secondary" style={{ textAlign: 'center', fontSize: 16 }}>
          Выберите, под кем войти
        </Typography.Paragraph>
        <Row gutter={[16, 16]}>
          {accounts.map((account) => (
            <Col xs={24} md={8} key={account.role}>
              <Card
                hoverable
                style={{ height: '100%' }}
                data-testid={`login-${account.role.toLowerCase()}`}
                onClick={() => {
                  signIn({ role: account.role, displayName: account.displayName })
                  const back = from && isOwnArea(account.role, from) ? from : null
                  navigate(back ?? homePath(account.role), { replace: true })
                }}
              >
                <div style={{ fontSize: 32, color: brand.red }}>{account.icon}</div>
                <Typography.Title level={4}>{account.title}</Typography.Title>
                <Typography.Text type="secondary">{account.description}</Typography.Text>
              </Card>
            </Col>
          ))}
        </Row>
        <Alert
          style={{ marginTop: 24 }}
          type="info"
          showIcon
          message="Демо-вход без пароля"
          description="Вход через Keycloak подключим, когда будет готова платформа. Все данные синтетические."
        />
      </div>
    </div>
  )
}
