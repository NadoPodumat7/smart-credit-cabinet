import { LogoutOutlined, UserOutlined } from '@ant-design/icons'
import { Avatar, Button, Space, Typography } from 'antd'
import { useNavigate } from 'react-router-dom'
import { t } from '@/copy'
import { useAuth } from '@/shared/auth/useAuth'

export function UserMenu({ inverted = false }: { inverted?: boolean }) {
  const { session, signOut } = useAuth()
  const navigate = useNavigate()
  if (!session) return null

  const { full_name, org_role, organization } = session.me
  // У клиента — компания и роль в ней: от роли зависит, какие кнопки он увидит
  const subtitle = [organization?.name, org_role && t(`org_role.${org_role}.title`)]
    .filter(Boolean)
    .join(' · ')

  return (
    <Space size="middle">
      <Space size={8}>
        <Avatar size="small" icon={<UserOutlined />} />
        <Space direction="vertical" size={0}>
          <Typography.Text style={{ color: inverted ? '#fff' : undefined }}>{full_name}</Typography.Text>
          {subtitle && (
            <Typography.Text
              type={inverted ? undefined : 'secondary'}
              style={{ fontSize: 12, color: inverted ? 'rgba(255,255,255,0.75)' : undefined }}
            >
              {subtitle}
            </Typography.Text>
          )}
        </Space>
      </Space>
      <Button
        type="text"
        icon={<LogoutOutlined />}
        style={{ color: inverted ? '#fff' : undefined }}
        onClick={() => {
          signOut()
          navigate('/login', { replace: true })
        }}
        data-testid="logout"
      >
        Выйти
      </Button>
    </Space>
  )
}
