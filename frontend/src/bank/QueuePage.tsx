import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Button, Card, Empty, Space, Table, Tag, Typography } from 'antd'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { assignApplication, getGetDossierQueryKey, useGetQueue } from '@/api/generated/endpoints/bank/bank'
import { ApplicationStatus } from '@/api/generated/model'
import type { QueueItem } from '@/api/generated/model'
import type { ApiError } from '@/api/errors'
import { t } from '@/copy'
import { Collage } from '@/shared/illustrations/Collage'
import { useAuth } from '@/shared/auth/useAuth'
import { formatRub } from '@/shared/format'
import { StatusTag } from '@/shared/ui/StatusTag'
import { GradeBadge, SlaTag } from './ui'

// Всё, что ждёт сотрудника: ручная проверка, дозапрос, ожидание источника
const QUEUE_STATUSES: ApplicationStatus[] = ['MANUAL_REVIEW', 'INFO_REQUESTED', 'ENRICHMENT_PENDING']

// Все поданные заявки, включая решённые: андеррайтер открывает их досье (TS-01.7, TS-02.5, TS-05.3)
const ALL_STATUSES = Object.values(ApplicationStatus).filter((s) => s !== 'DRAFT')

type Filter = 'ALL' | 'MANUAL_REVIEW' | 'INFO_REQUESTED' | 'ENRICHMENT_PENDING' | 'MINE' | 'BREACHED' | 'EVERYTHING'

const FILTERS: { key: Filter; label: string }[] = [
  { key: 'ALL', label: 'Ждут сотрудника' },
  { key: 'MANUAL_REVIEW', label: t('status_bank.MANUAL_REVIEW') },
  { key: 'INFO_REQUESTED', label: t('status_bank.INFO_REQUESTED') },
  { key: 'ENRICHMENT_PENDING', label: t('status_bank.ENRICHMENT_PENDING') },
  { key: 'BREACHED', label: t('sla.BREACHED') },
  { key: 'MINE', label: 'Мои' },
  { key: 'EVERYTHING', label: 'Все заявки' },
]

export function QueuePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { session } = useAuth()
  const [filter, setFilter] = useState<Filter>('ALL')
  // Очередь без SSE — перечитываем раз в 10 секунд
  // paramsSerializer: API ждёт status=A&status=B (style form, explode), а не status[]=A
  const queue = useGetQueue(
    { status: QUEUE_STATUSES, limit: 100 },
    { query: { refetchInterval: 10_000 }, request: { paramsSerializer: { indexes: null } } },
  )
  const items = queue.data?.items ?? []
  const everything = useGetQueue(
    { status: ALL_STATUSES, limit: 100 },
    { query: { refetchInterval: 10_000 }, request: { paramsSerializer: { indexes: null } } },
  )
  // Новые сверху: здесь важнее, что изменилось недавно, чем SLA
  const allItems = [...(everything.data?.items ?? [])].sort((a, b) => b.updated_at.localeCompare(a.updated_at))

  const assign = useMutation<unknown, ApiError, QueueItem>({
    mutationFn: (item) => assignApplication(item.id, { version: item.version }),
    onSettled: (_data, _error, item) => {
      void queue.refetch()
      void queryClient.invalidateQueries({ queryKey: getGetDossierQueryKey(item.id) })
    },
    onSuccess: (_data, item) => navigate(`/bank/applications/${item.id}`, { viewTransition: true }),
  })

  const matches = (item: QueueItem, key: Filter) => {
    if (key === 'ALL' || key === 'EVERYTHING') return true
    if (key === 'MINE') return item.assignee?.user_id === session?.me.id
    if (key === 'BREACHED') return item.sla === 'BREACHED'
    return item.status === key
  }
  const source = (key: Filter) => (key === 'EVERYTHING' ? allItems : items)
  const visible = source(filter).filter((item) => matches(item, filter))

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div className="bank-head">
        <div>
          <Typography.Title level={1} className="bank-title">
            Очередь заявок
          </Typography.Title>
          <Typography.Text type="secondary">Сначала — заявки, у которых скоро истечёт SLA</Typography.Text>
        </div>
        <div className="queue-head-side">
          <Tag color="success" style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <span className="live-dot" />
            Обновляется сама
          </Tag>
          {/* Переговорная — вырезка в шапке рабочего места сотрудника */}
          <div className="queue-head-art">
            <Collage scene="boardroom" />
          </div>
        </div>
      </div>

      <div className="queue-filters" role="tablist">
        {FILTERS.map((f) => {
          const count = source(f.key).filter((item) => matches(item, f.key)).length
          return (
            <button
              key={f.key}
              type="button"
              role="tab"
              aria-selected={filter === f.key}
              className="queue-filter"
              onClick={() => setFilter(f.key)}
              data-testid={`queue-filter-${f.key}`}
            >
              {f.label}
              <span className={count ? 'queue-count num' : 'queue-count queue-count-zero num'}>{count}</span>
            </button>
          )
        })}
      </div>

      <Card className="hud" styles={{ body: { padding: 0 } }}>
        <Table<QueueItem>
          className="apps-table"
          rowKey="id"
          loading={filter === 'EVERYTHING' ? everything.isPending : queue.isPending}
          dataSource={visible}
          pagination={false}
          scroll={{ x: 980 }}
          onRow={(item) => ({
            onClick: () => navigate(`/bank/applications/${item.id}`, { viewTransition: true }),
            style: { cursor: 'pointer' },
            'data-testid': `queue-${item.number}`,
          })}
          locale={{
            emptyText: (
              <Empty image={<Collage scene="empty" style={{ width: 160, margin: '0 auto' }} />} styles={{ image: { height: 'auto' } }} description={t('common.empty_queue')} />
            ),
          }}
          columns={[
            { title: 'Заявка', dataIndex: 'number', render: (value: string) => <span className="num">{value}</span> },
            {
              title: 'Компания',
              dataIndex: 'organization_name',
              render: (name: string, item) => (
                <div>
                  <div>{name}</div>
                  {item.organization_inn_masked && (
                    <Typography.Text type="secondary" className="num" style={{ fontSize: 12 }}>
                      ИНН {item.organization_inn_masked}
                    </Typography.Text>
                  )}
                </div>
              ),
            },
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
            { title: 'Рейтинг', dataIndex: 'grade', align: 'center', render: (grade?: string | null) => <GradeBadge grade={grade} /> },
            {
              title: 'Статус',
              dataIndex: 'status',
              render: (status: QueueItem['status'], item) => (
                <div>
                  <StatusTag status={status} bank />
                  {item.manual_reason_codes?.map((code) => (
                    <div key={code} className="queue-reason">
                      {t(`reason_codes.${code}.bank`)}
                    </div>
                  ))}
                </div>
              ),
            },
            { title: 'SLA', dataIndex: 'sla', render: (sla: QueueItem['sla'], item) =>
                // SLA есть только у заявок, которые ждут сотрудника
                QUEUE_STATUSES.includes(item.status) ? <SlaTag sla={sla} dueAt={item.sla_due_at} /> : null,
            },
            {
              title: '',
              key: 'assignee',
              render: (_: unknown, item) =>
                item.assignee ? (
                  <Typography.Text type="secondary">{item.assignee.name ?? t(`actor.${item.assignee.type}`)}</Typography.Text>
                ) : item.status === 'MANUAL_REVIEW' && session?.me.role === 'UNDERWRITER' ? (
                  <Button
                    type="primary"
                    size="small"
                    loading={assign.isPending && assign.variables?.id === item.id}
                    onClick={(e) => {
                      e.stopPropagation()
                      assign.mutate(item)
                    }}
                    data-testid={`queue-assign-${item.number}`}
                  >
                    Взять в работу
                  </Button>
                ) : null,
            },
          ]}
        />
      </Card>
    </Space>
  )
}
