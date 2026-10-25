import { BankOutlined, SafetyCertificateOutlined, ShopOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Col, Form, Grid, Input, Row, Space, Tag, Typography } from 'antd'
import { useRef, type ReactNode } from 'react'
import type { InputRef } from 'antd'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { brand } from '@/app/theme'
import { describeError } from '@/api/errors'
import { useLogin } from '@/api/generated/endpoints/auth/auth'
import type { LoginRequest } from '@/api/generated/model'
import { homePath, isOwnArea, sessionFromToken } from '@/shared/auth/session'
import { useAuth } from '@/shared/auth/useAuth'
import { Collage } from '@/shared/illustrations/Collage'
import { MoneyRainLogo } from '@/shared/layouts/Logo'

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
    accounts: [{ login: 'admin', hint: 'очередь; политика — через API' }],
  },
]

export function LoginPage() {
  const { session, signIn } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from
  const [form] = Form.useForm<LoginRequest>()
  const passwordRef = useRef<InputRef>(null)
  const screens = Grid.useBreakpoint()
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
      <div style={{ width: '100%', maxWidth: 1080 }}>
        <Row gutter={[24, 24]} align="stretch" style={{ marginBottom: 32 }}>
          {/* Левая половина — красная панель с белым логотипом, как фирменный блок Альфы */}
          <Col xs={24} md={13}>
            {/* Плакат: красный лист, коллаж «рост» и заголовок чёрной краской, как на афише */}
            <div className="login-hero" style={{ padding: screens.md ? 36 : 22 }}>
              <div style={{ height: screens.md ? 120 : 90, display: 'flex', alignItems: 'center' }}>
                {/* Логотип собирается по кругу и в полном виде шире, чем кажется: масштаб — чтобы не залезать под вырезку */}
                <MoneyRainLogo scale={screens.xl ? 0.8 : 0.75} />
              </div>
              <Collage scene="boardroom" className="login-collage" />
              <Typography.Title level={1} className="login-title" style={{ fontSize: screens.md ? 80 : 50 }}>
                {['Умный', 'кредитный', 'кабинет'].join('\n')}
              </Typography.Title>
            </div>
          </Col>
          <Col xs={24} md={11} style={{ display: 'flex', alignItems: 'center' }}>
            <Card className="hud" style={{ width: '100%', maxWidth: 420, margin: '0 auto' }} styles={{ body: { padding: 28 } }}>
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
          </Col>
        </Row>

        <Typography.Paragraph type="secondary" style={{ textAlign: 'center' }}>
          Демо-учётки: выберите логин, пароль — из README (по умолчанию <Typography.Text code>demo</Typography.Text>)
        </Typography.Paragraph>
        <Row gutter={[16, 16]}>
          {demoGroups.map((group, index) => (
            <Col xs={24} md={8} key={group.title}>
              <Card className="pass-card ticket" style={{ height: '100%', animationDelay: `${index * 40}ms` }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ fontSize: 28, color: brand.red }}>{group.icon}</div>
                  <span className="eyebrow num">{String(index + 1).padStart(2, '0')}</span>
                </div>
                <Typography.Title level={4}>{group.title}</Typography.Title>
                <Space direction="vertical" size={6}>
                  {group.accounts.map((account) => (
                    <Space key={account.login} size={6} wrap>
                      <Tag
                        className="demo-chip"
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
      </div>
    </div>
  )
}
