import { BankOutlined, SafetyCertificateOutlined, ShopOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Col, Form, Input, Row, Space, Tag, Typography } from 'antd'
import { useRef, type ReactNode } from 'react'
import type { InputRef } from 'antd'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { brand } from '@/app/theme'
import { describeError } from '@/api/errors'
import { useLogin } from '@/api/generated/endpoints/auth/auth'
import type { LoginRequest } from '@/api/generated/model'
import { homePath, isOwnArea, sessionFromToken } from '@/shared/auth/session'
import { useAuth } from '@/shared/auth/useAuth'

interface DemoGroup {
  title: string
  icon: ReactNode
  accounts: { login: string; hint: string }[]
}

// Демо-учётки из README. Компании персон сюда не копируем: организацию клиента
// бэкенд определяет по учётке и отдаёт в me.organization.
const demoGroups: DemoGroup[] = [
  {
    title: 'Предприниматель',
    icon: <ShopOutlined />,
    accounts: [
      { login: 'client.green', hint: 'автоодобрение' },
      { login: 'client.yellow', hint: 'контрпредложение' },
      { login: 'client.info', hint: 'дозапрос' },
      { login: 'client.manual', hint: 'ручная проверка' },
      { login: 'client.red', hint: 'отказ' },
      { login: 'accountant.green', hint: 'бухгалтер, без подачи и подписи' },
    ],
  },
  {
    title: 'Андеррайтер',
    icon: <BankOutlined />,
    accounts: [{ login: 'underwriter', hint: 'очередь, досье, решение' }],
  },
  {
    title: 'Администратор',
    icon: <SafetyCertificateOutlined />,
    accounts: [{ login: 'admin', hint: 'кредитная политика' }],
  },
]

export function LoginPage() {
  const { session, signIn } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from
  const [form] = Form.useForm<LoginRequest>()
  const passwordRef = useRef<InputRef>(null)
  // Ошибку входа показываем в форме, а не всплывающим уведомлением
  const login = useLogin({ mutation: { meta: { silent: true } } })

  if (session) return <Navigate to={homePath(session.me.role)} replace />

  const submit = (values: LoginRequest) =>
    login.mutate(
      { data: values },
      {
        onSuccess: (token) => {
          signIn(sessionFromToken(token))
          const role = token.me.role
          const back = from && isOwnArea(role, from) ? from : null
          navigate(back ?? homePath(role), { replace: true })
        },
      },
    )

  const pick = (value: string) => {
    form.setFieldValue('login', value)
    login.reset()
    passwordRef.current?.focus()
  }

  return (
    <div style={{ minHeight: '100%', display: 'grid', placeItems: 'center', padding: 16 }}>
      <div style={{ width: '100%', maxWidth: 880 }}>
        <Typography.Title level={1} style={{ textAlign: 'center' }}>
          Умный кредитный кабинет
        </Typography.Title>

        <Card style={{ maxWidth: 400, margin: '0 auto 24px' }}>
          <Form form={form} layout="vertical" requiredMark={false} onFinish={submit} disabled={login.isPending}>
            <Form.Item name="login" label="Логин" rules={[{ required: true, message: 'Введите логин' }]}>
              <Input autoComplete="username" autoFocus data-testid="login-input" />
            </Form.Item>
            <Form.Item name="password" label="Пароль" rules={[{ required: true, message: 'Введите пароль' }]}>
              <Input.Password ref={passwordRef} autoComplete="current-password" data-testid="password-input" />
            </Form.Item>
            {login.error && (
              <Alert
                type="error"
                showIcon
                style={{ marginBottom: 16 }}
                message={describeError(login.error).title}
                description={describeError(login.error).description}
              />
            )}
            <Button type="primary" htmlType="submit" block loading={login.isPending} data-testid="login-submit">
              Войти
            </Button>
          </Form>
        </Card>

        <Typography.Paragraph type="secondary" style={{ textAlign: 'center' }}>
          Демо-учётки: выберите логин, пароль — из README (по умолчанию <Typography.Text code>demo</Typography.Text>)
        </Typography.Paragraph>
        <Row gutter={[16, 16]}>
          {demoGroups.map((group) => (
            <Col xs={24} md={8} key={group.title}>
              <Card style={{ height: '100%' }}>
                <div style={{ fontSize: 32, color: brand.red }}>{group.icon}</div>
                <Typography.Title level={4}>{group.title}</Typography.Title>
                <Space direction="vertical" size={4}>
                  {group.accounts.map((account) => (
                    <Space key={account.login} size={4} wrap>
                      <Tag
                        style={{ cursor: 'pointer' }}
                        onClick={() => pick(account.login)}
                        data-testid={`demo-${account.login}`}
                      >
                        {account.login}
                      </Tag>
                      <Typography.Text type="secondary">{account.hint}</Typography.Text>
                    </Space>
                  ))}
                </Space>
              </Card>
            </Col>
          ))}
        </Row>
        <Alert
          style={{ marginTop: 24 }}
          type="info"
          showIcon
          message="Все компании и данные вымышленные"
        />
      </div>
    </div>
  )
}
