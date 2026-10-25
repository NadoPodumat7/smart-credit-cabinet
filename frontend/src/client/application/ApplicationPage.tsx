import { ArrowLeftOutlined } from '@ant-design/icons'
import { Button, Card, ConfigProvider, Grid, Popconfirm, Result, Space, Tag, Typography } from 'antd'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { idempotent, useApplicationCommand } from '@/api/applicationCommands'
import { useLiveApplication } from '@/api/applicationEvents'
import { cancelApplication, submitApplication } from '@/api/generated/endpoints/applications/applications'
import type { Application, ApplicationStatus } from '@/api/generated/model'
import { graphitePanel } from '@/app/theme'
import { t } from '@/copy'
import { statusTexts } from '@/copy/status'
import { formatMonths, formatRub } from '@/shared/format'
import { Collage } from '@/shared/illustrations/Collage'
import { sceneForStatus } from '@/shared/illustrations/scenes'
import { CountingMachine } from '@/shared/ui/CountingMachine'
import { StatusTag } from '@/shared/ui/StatusTag'
import { ContractSection } from './ContractSection'
import { DecisionSection } from './DecisionSection'
import { HistorySection } from './HistorySection'
import { InfoRequestSection } from './InfoRequestSection'

// Банк работает над заявкой — в блоке статуса крутится счётная машинка
const WORKING = new Set<ApplicationStatus>([
  'SUBMITTED',
  'VALIDATING',
  'ENRICHING',
  'ENRICHMENT_PENDING',
  'SCORING',
  'DECISION',
  'MANUAL_REVIEW',
  'OFFER_ACCEPTED',
  'SIGNED',
  'DISBURSING',
])

/** Что сейчас, что дальше и когда — главный блок карточки */
function StatusCard({ application, live }: { application: Application; live: boolean }) {
  const screens = Grid.useBreakpoint()
  const { status } = application
  const texts = statusTexts(status, application.status_context)
  const conditions = [
    application.product_code && t(`product.${application.product_code}.name`),
    application.amount_rub && formatRub(application.amount_rub),
    application.term_months && formatMonths(application.term_months),
  ].filter(Boolean)
  const steps = [texts.now, texts.next, texts.when].filter(Boolean)

  return (
    // Графитовая панель — главный блок страницы, контрастом выделен среди белых карточек
    <ConfigProvider theme={graphitePanel}>
      {/* key по статусу: при смене статуса блок вспыхивает и заголовок заново проявляется */}
      <Card key={status} className="hud flash status-panel" styles={{ body: { padding: screens.md ? 32 : 20 } }}>
        <div style={{ position: 'relative', display: 'flex', gap: 24, alignItems: 'center' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
              <Typography.Text type="secondary" className="num">
                Заявка № {application.number}
                {conditions.length > 0 && ` · ${conditions.join(' · ')}`}
              </Typography.Text>
              {/* Без SSE статус всё равно обновится опросом, просто медленнее */}
              <Tag color={live ? 'success' : 'default'} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                {live && <span className="live-dot" />}
                {live ? 'Обновляется сама' : 'Обновление раз в 10 с'}
              </Tag>
            </Space>
            <Space align="center" style={{ marginTop: 12 }} wrap>
              <Typography.Title
                level={2}
                className="scanin"
                style={{ margin: 0, fontSize: screens.md ? 42 : 30, fontWeight: 800, letterSpacing: '-0.03em', lineHeight: 1.05 }}
                data-testid="application-status"
              >
                {texts.title}
              </Typography.Title>
              <StatusTag status={status} />
            </Space>
          </div>
          {/* У шага есть своя сцена — коллаж; иначе, пока банк считает, крутится счётная машинка */}
          {screens.sm && WORKING.has(status) && !sceneForStatus(status) && <CountingMachine scale={0.85} />}
          {screens.sm && sceneForStatus(status) && (
            <div className="status-art">
              <Collage scene={sceneForStatus(status)!} stamp={status === 'COUNTER_OFFER' ? 'УСЛОВИЯ' : 'ОДОБРЕНО'} backdrop />
            </div>
          )}
        </div>
        <div
          className="status-steps"
          style={{ gridTemplateColumns: `repeat(auto-fit, minmax(${screens.md ? 220 : 180}px, 1fr))` }}
        >
          {steps.map((text, index) => (
            <div key={index} className="status-step">
              <span className="eyebrow">{String(index + 1).padStart(2, '0')}</span>
              <Typography.Text style={{ fontSize: index === 0 ? 16 : 15, lineHeight: 1.5 }} type={index === 2 ? 'secondary' : undefined}>
                {text}
              </Typography.Text>
            </div>
          ))}
        </div>
      </Card>
    </ConfigProvider>
  )
}

/** Действия над самой заявкой: дозаполнить и подать черновик, отменить */
function ApplicationActions({ application }: { application: Application }) {
  const navigate = useNavigate()
  const { id, version } = application
  const actions = new Set(application.available_actions ?? [])
  const submit = useApplicationCommand(id, () => submitApplication(id, { version }, idempotent()))
  const cancel = useApplicationCommand(id, () => cancelApplication(id, { version }))

  if (!actions.has('EDIT') && !actions.has('SUBMIT') && !actions.has('CANCEL')) return null

  return (
    <Space wrap>
      {actions.has('EDIT') && (
        <Button size="large" onClick={() => navigate(`/applications/${id}/edit`)}>
          Продолжить заполнение
        </Button>
      )}
      {actions.has('SUBMIT') && (
        <Button type="primary" size="large" loading={submit.isPending} onClick={() => submit.mutate(undefined)}>
          {t('form.submit')}
        </Button>
      )}
      {actions.has('CANCEL') && (
        <Popconfirm
          title="Отменить заявку?"
          description="Заявка закроется. Новую можно подать в любой момент."
          okText="Отменить заявку"
          cancelText="Назад"
          onConfirm={() => cancel.mutate(undefined)}
        >
          <Button size="large" danger loading={cancel.isPending}>
            Отменить заявку
          </Button>
        </Popconfirm>
      )}
    </Space>
  )
}

export function ApplicationPage() {
  const { id = '' } = useParams()
  const { query, live } = useLiveApplication(id)
  const application = query.data

  if (query.isPending) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', minHeight: 320 }}>
        <CountingMachine />
      </div>
    )
  }
  if (!application) {
    return (
      <Result
        status="404"
        title={t('errors.NOT_FOUND')}
        extra={
          <Link to="/applications">
            <Button type="primary">К списку заявок</Button>
          </Link>
        }
      />
    )
  }

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Link to="/applications" viewTransition>
        <ArrowLeftOutlined /> Мои заявки
      </Link>
      <StatusCard application={application} live={live} />
      <InfoRequestSection application={application} />
      <DecisionSection application={application} />
      <ContractSection application={application} />
      <ApplicationActions application={application} />
      <HistorySection id={application.id} />
    </Space>
  )
}
