import { PlusOutlined } from '@ant-design/icons'
import { Button, Card, Empty, Space, Table, Typography } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useListMyApplications } from '@/api/generated/endpoints/applications/applications'
import type { ApplicationSummary } from '@/api/generated/model'
import { t } from '@/copy'
import { Collage } from '@/shared/illustrations/Collage'
import { formatDate, formatMonths, formatRub } from '@/shared/format'
import { StatusTag } from '@/shared/ui/StatusTag'

/** Черновик открываем в анкете, остальные — в карточке со статусом */
function applicationPath(application: ApplicationSummary) {
  return application.status === 'DRAFT'
    ? `/applications/${application.id}/edit`
    : `/applications/${application.id}`
}

export function ApplicationsPage() {
  const navigate = useNavigate()
  const { data = [], isPending } = useListMyApplications()

  return (
    <Card className="hud">
      <Space style={{ width: '100%', justifyContent: 'space-between', marginBottom: 20 }} wrap>
        <Typography.Title level={2} style={{ margin: 0, fontWeight: 800, letterSpacing: '-0.03em' }}>
          Мои заявки
        </Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/applications/new', { viewTransition: true })}>
          Новая заявка
        </Button>
      </Space>

      <Table<ApplicationSummary>
        className="apps-table"
        rowKey="id"
        loading={isPending}
        dataSource={data}
        pagination={false}
        scroll={{ x: 'max-content' }}
        onRow={(application) => ({
          onClick: () => navigate(applicationPath(application), { viewTransition: true }),
          style: { cursor: 'pointer' },
          'data-testid': `application-${application.number}`,
        })}
        locale={{
          emptyText: (
            <Empty image={<Collage scene="empty" style={{ width: 200, margin: '0 auto' }} />} styles={{ image: { height: 'auto' } }} description={t('common.empty_applications')}>
              <Button type="primary" onClick={() => navigate('/', { viewTransition: true })}>
                Подобрать кредит
              </Button>
            </Empty>
          ),
        }}
        columns={[
          { title: 'Номер', dataIndex: 'number', render: (value: string) => <span className="num">{value}</span> },
          {
            title: 'Продукт',
            dataIndex: 'product_code',
            render: (code?: string) => (code ? t(`product.${code}.name`) : '—'),
          },
          {
            title: 'Сумма',
            dataIndex: 'amount_rub',
            align: 'right',
            render: (value?: number) => (value ? <span className="num">{formatRub(value)}</span> : '—'),
          },
          {
            title: 'Срок',
            dataIndex: 'term_months',
            render: (value?: number) => (value ? formatMonths(value) : '—'),
          },
          {
            title: 'Статус',
            dataIndex: 'status',
            render: (status: ApplicationSummary['status']) => <StatusTag status={status} />,
          },
          { title: 'Обновлена', dataIndex: 'updated_at', render: (value: string) => formatDate(value) },
        ]}
      />
    </Card>
  )
}
