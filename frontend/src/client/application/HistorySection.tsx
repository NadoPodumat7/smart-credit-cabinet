import { Card, Timeline, Typography } from 'antd'
import { useGetApplicationHistory } from '@/api/generated/endpoints/applications/applications'
import type { StatusTransition } from '@/api/generated/model'
import { t } from '@/copy'
import { formatDateTime } from '@/shared/format'

function actorText({ actor }: StatusTransition) {
  const role = t(`actor.${actor.type}`)
  // У системы name — шаг конвейера, клиенту он ничего не скажет
  return actor.name && actor.type !== 'SYSTEM' ? `${role} · ${actor.name}` : role
}

/** История статусов: кто и когда перевёл заявку. bank — тексты для сотрудника и шаги конвейера */
export function HistorySection({ id, bank = false }: { id: string; bank?: boolean }) {
  const { data = [], isPending } = useGetApplicationHistory(id)

  return (
    <Card title="История" loading={isPending} className="history-card">
      <Timeline
        items={data.map((transition) => ({
          key: transition.id,
          color: transition.to === 'REJECTED' ? 'red' : transition.to === 'DISBURSED' ? 'green' : 'gray',
          children: (
            <>
              <Typography.Text strong>
                {bank ? t(`status_bank.${transition.to}`) : t(`status.${transition.to}.title`)}
              </Typography.Text>
              <br />
              <Typography.Text type="secondary">
                {formatDateTime(transition.occurred_at)} · {actorText(transition)}
                {bank && transition.actor.type === 'SYSTEM' && transition.actor.name ? ` · ${transition.actor.name}` : ''}
              </Typography.Text>
              {transition.comment && <Typography.Paragraph style={{ margin: '4px 0 0' }}>{transition.comment}</Typography.Paragraph>}
            </>
          ),
        }))}
      />
    </Card>
  )
}
