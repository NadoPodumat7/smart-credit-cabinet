import { Card, Tag, Typography } from 'antd'
import type { ReactNode } from 'react'

/** Временная страница-заглушка: что здесь будет и когда. Уходит по мере готовности экранов. */
export function PagePlaceholder({
  title,
  description,
  eta,
  children,
}: {
  title: string
  description: string
  eta: string
  children?: ReactNode
}) {
  return (
    <Card>
      <Typography.Title level={2} style={{ marginTop: 0 }}>
        {title}
      </Typography.Title>
      <Typography.Paragraph type="secondary">{description}</Typography.Paragraph>
      <Tag color="processing">Экран в работе · {eta}</Tag>
      {children}
    </Card>
  )
}
