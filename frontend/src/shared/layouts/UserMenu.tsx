import { LogoutOutlined, UserOutlined } from '@ant-design/icons'
import { Avatar, Button, Space, Typography } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/shared/auth/useAuth'

export function UserMenu({ inverted = false }: { inverted?: boolean }) {
  const { session, signOut } = useAuth()
  const navigate = useNavigate()
  if (!session) return null

  return (
    <Space size="middle">
      <Space size={8}>
        <Avatar size="small" icon={<UserOutlined />} />
        <Typography.Text style={{ color: inverted ? '#fff' : undefined }}>
          {session.displayName}
        </Typography.Text>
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
