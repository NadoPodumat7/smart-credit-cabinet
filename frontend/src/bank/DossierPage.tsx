import { ArrowLeftOutlined, FileOutlined } from '@ant-design/icons'
import { useQueryClient } from '@tanstack/react-query'
import { Card, Col, Descriptions, Empty, Grid, Result, Row, Space, Tag, Timeline, Typography } from 'antd'
import { Link, useParams } from 'react-router-dom'
import { useApplicationEvents } from '@/api/applicationEvents'
import { getGetDossierQueryKey, useGetDossier } from '@/api/generated/endpoints/bank/bank'
import type { Dossier, StatusTransition } from '@/api/generated/model'
import { t } from '@/copy'
import { infoRequestText } from '@/copy/status'
import { formatDate, formatDateTime, formatMonths, formatNumber, formatRub } from '@/shared/format'
import { StatusTag } from '@/shared/ui/StatusTag'
import { ActionsCard } from './dossier/ActionsCard'
import { FactorsSection, ScorePanel } from './dossier/ScoreSection'
import { reasonText } from './dossier/text'
import { SourcesSection } from './dossier/SourcesSection'
import { SlaTag } from './ui'

// Без SSE досье перечитываем опросом
const FALLBACK_POLL_MS = 10_000

const money = (value?: number | null) => (value || value === 0 ? <span className="num">{formatRub(value)}</span> : '—')

/** Анкета клиента и данные организации из ЕГРЮЛ */
function FormSection({ dossier }: { dossier: Dossier }) {
  const app = dossier.application
  const org = app.organization
  return (
    <Card title="Анкета" data-testid="dossier-form">
      <Descriptions column={{ xs: 1, sm: 1, md: 2, lg: 2, xl: 2, xxl: 2 }} layout="vertical" size="small" colon={false}>
        <Descriptions.Item label="Продукт">{app.product_code ? t(`product.${app.product_code}.name`) : '—'}</Descriptions.Item>
        <Descriptions.Item label={t('form.amount.label')}>{money(app.amount_rub)}</Descriptions.Item>
        <Descriptions.Item label={t('form.term.label')}>{app.term_months ? formatMonths(app.term_months) : '—'}</Descriptions.Item>
        <Descriptions.Item label={t('form.purpose.label')}>{app.purpose || '—'}</Descriptions.Item>
        <Descriptions.Item label={t('form.declared_monthly_revenue.label')}>{money(app.declared_monthly_revenue_rub)}</Descriptions.Item>
        <Descriptions.Item label={t('form.current_loans_payment.label')}>{money(app.current_loans_payment_rub)}</Descriptions.Item>
        <Descriptions.Item label={t('form.collateral.label')} span={{ xs: 1, sm: 1, md: 2, lg: 2, xl: 2, xxl: 2 }}>
          {app.collateral ? (
            <>
              {t(`collateral.${app.collateral.type}`)} · {money(app.collateral.value_rub)}
              {app.collateral.description && ` · ${app.collateral.description}`}
            </>
          ) : (
            'нет'
          )}
        </Descriptions.Item>
      </Descriptions>
      {org && (
        <>
          <div className="eyebrow" style={{ margin: '16px 0 8px' }}>
            {t('form.autofill_badge')}
          </div>
          <Descriptions column={{ xs: 1, sm: 1, md: 2, lg: 2, xl: 2, xxl: 2 }} layout="vertical" size="small" colon={false}>
            <Descriptions.Item label="ИНН">
              <span className="num">{org.inn}</span>
            </Descriptions.Item>
            <Descriptions.Item label={t('form.ogrn.label')}>
              <span className="num">{org.ogrn ?? '—'}</span>
            </Descriptions.Item>
            <Descriptions.Item label={t('form.okved.label')}>
              {[org.okved_main, org.okved_name].filter(Boolean).join(' — ') || '—'}
            </Descriptions.Item>
            <Descriptions.Item label={t('form.registration_date.label')}>
              {org.registration_date ? formatDate(org.registration_date) : '—'}
            </Descriptions.Item>
            <Descriptions.Item label={t('form.director.label')}>{org.director ?? '—'}</Descriptions.Item>
            <Descriptions.Item label="Адрес">{org.address ?? '—'}</Descriptions.Item>
          </Descriptions>
        </>
      )}
    </Card>
  )
}

/** Дозапросы и присланные документы: что просили, что ответил клиент */
function InfoRequestsSection({ dossier }: { dossier: Dossier }) {
  const requests = dossier.info_requests ?? []
  const documents = dossier.documents ?? []
  if (!requests.length && !documents.length) return null
  return (
    <Card title="Дозапросы и документы" data-testid="dossier-info-requests">
      <Space direction="vertical" style={{ width: '100%' }} size="middle">
        {requests.map((request) => {
          const files = documents.filter((d) => d.info_request_id === request.id)
          return (
            <div key={request.id} className="dossier-request">
              <Space style={{ justifyContent: 'space-between', width: '100%' }} wrap>
                <Typography.Text strong>{infoRequestText(request)}</Typography.Text>
                <Tag color={request.status === 'OPEN' ? 'warning' : request.status === 'EXPIRED' ? 'default' : 'success'}>
                  {request.status === 'OPEN' ? `ждём до ${formatDate(request.due_at)}` : request.status === 'EXPIRED' ? 'срок истёк' : 'ответ получен'}
                </Tag>
              </Space>
              <Typography.Text type="secondary" style={{ fontSize: 13 }}>
                {formatDateTime(request.created_at)} · {t(`actor.${request.created_by.type}`)}
                {request.created_by.name && request.created_by.type !== 'SYSTEM' ? ` · ${request.created_by.name}` : ''}
                {request.comment && ` · «${request.comment}»`}
              </Typography.Text>
              {request.answer_text && <Typography.Paragraph style={{ margin: '6px 0 0' }}>{request.answer_text}</Typography.Paragraph>}
              {files.map((file) => (
                <div key={file.id} className="dossier-file">
                  <FileOutlined /> {file.filename}
                  <Typography.Text type="secondary"> · {t(`document_kind.${file.kind}`)} · {formatNumber(Math.ceil(file.size_bytes / 1024))} КБ</Typography.Text>
                </div>
              ))}
            </div>
          )
        })}
        {documents
          .filter((d) => !d.info_request_id)
          .map((file) => (
            <div key={file.id} className="dossier-file">
              <FileOutlined /> {file.filename}
              <Typography.Text type="secondary"> · {t(`document_kind.${file.kind}`)}</Typography.Text>
            </div>
          ))}
      </Space>
    </Card>
  )
}

/** Все решения по заявке: автоматические и ручные, с автором и комментарием */
function DecisionsSection({ dossier }: { dossier: Dossier }) {
  const decisions = dossier.decisions ?? []
  if (!decisions.length) return null
  return (
    <Card title="Решения" data-testid="dossier-decisions">
      <Space direction="vertical" style={{ width: '100%' }} size="middle">
        {decisions.map((decision) => (
          <div key={decision.id} className="dossier-request">
            <Space wrap>
              <Typography.Text strong>{t(`status_bank.${decision.outcome}`)}</Typography.Text>
              <Tag>{t(`decision_type.${decision.decided_by}`)}</Tag>
              <Typography.Text type="secondary" style={{ fontSize: 13 }}>
                {formatDateTime(decision.decided_at)}
                {decision.author?.name && decision.decided_by === 'MANUAL' ? ` · ${decision.author.name}` : ''} · политика{' '}
                {decision.policy_version}
              </Typography.Text>
            </Space>
            {decision.comment && <Typography.Paragraph style={{ margin: '4px 0 0' }}>«{decision.comment}»</Typography.Paragraph>}
            {decision.reason_codes.length > 0 && (
              <div style={{ marginTop: 4 }}>
                {decision.reason_codes.map((code) => (
                  <Tag key={code} className="tag-wrap">
                    {reasonText(code)}
                  </Tag>
                ))}
              </div>
            )}
            {decision.offers?.map((offer) => (
              <div key={offer.id} className="num dossier-offer">
                {t(`alternatives.${offer.kind}.title`)}: {formatRub(offer.amount_rub)} · {formatMonths(offer.term_months)} ·{' '}
                {offer.rate_pct} % · {formatRub(offer.monthly_payment_rub)}/мес.
              </div>
            ))}
          </div>
        ))}
      </Space>
    </Card>
  )
}

function actorText({ actor }: StatusTransition) {
  const role = t(`actor.${actor.type}`)
  return actor.name ? `${role} · ${actor.name}` : role
}

/** История статусов для сотрудника: шаги конвейера, причины и correlation-id */
function HistoryTimeline({ history }: { history: StatusTransition[] }) {
  return (
    <Card title="История" className="history-card" data-testid="dossier-history">
      <Timeline
        items={history.map((row) => ({
          key: row.id,
          color: row.to === 'REJECTED' ? 'red' : row.to === 'DISBURSED' || row.to === 'APPROVED' ? 'green' : 'gray',
          children: (
            <>
              <Typography.Text strong>{t(`status_bank.${row.to}`)}</Typography.Text>
              <br />
              <Typography.Text type="secondary" style={{ fontSize: 13 }}>
                {formatDateTime(row.occurred_at)} · {actorText(row)}
                {row.reason && ` · ${reasonText(row.reason)}`}
              </Typography.Text>
              {row.comment && <Typography.Paragraph style={{ margin: '4px 0 0' }}>{row.comment}</Typography.Paragraph>}
              {row.correlation_id && (
                <Typography.Text type="secondary" className="num" style={{ fontSize: 11, display: 'block' }} copyable={{ text: row.correlation_id }}>
                  {row.correlation_id.slice(0, 8)}
                </Typography.Text>
              )}
            </>
          ),
        }))}
      />
    </Card>
  )
}

/** Досье андеррайтера: всё о заявке на одном экране и решение рядом */
export function DossierPage() {
  const { id = '' } = useParams()
  const screens = Grid.useBreakpoint()
  const queryClient = useQueryClient()

  // Конвейер или клиент сменили статус — перечитываем досье без перезагрузки
  const live = useApplicationEvents(id, () => {
    void queryClient.invalidateQueries({ queryKey: getGetDossierQueryKey(id) })
  })
  const { data: dossier, isPending, isError } = useGetDossier(id, {
    query: { refetchInterval: live ? false : FALLBACK_POLL_MS },
  })

  if (isPending) return <Card loading />
  if (isError || !dossier) return <Result status="404" title={t('errors.NOT_FOUND')} extra={<Link to="/bank/queue">К очереди</Link>} />

  const { application } = dossier
  const org = application.organization

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Link to="/bank/queue" viewTransition>
        <ArrowLeftOutlined /> Очередь
      </Link>

      <div className="bank-head">
        <div>
          <Typography.Text type="secondary" className="num">
            Заявка № {application.number}
          </Typography.Text>
          <Typography.Title level={1} className="bank-title" data-testid="dossier-title">
            {org?.name ?? 'Организация'}
          </Typography.Title>
          <Space wrap>
            <StatusTag status={application.status} bank />
            {dossier.sla && application.status === 'MANUAL_REVIEW' && <SlaTag sla={dossier.sla} dueAt={dossier.sla_due_at} />}
            {dossier.assignee && <Tag>{dossier.assignee.name ?? t('actor.UNDERWRITER')}</Tag>}
          </Space>
        </div>
        <Tag color={live ? 'success' : 'default'} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
          {live && <span className="live-dot" />}
          {live ? 'Обновляется сама' : 'Обновление раз в 10 с'}
        </Tag>
      </div>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={8} order={screens.lg ? 2 : 1}>
          <div className="dossier-side">
            <ScorePanel score={dossier.score} recommendation={dossier.recommendation} decisions={dossier.decisions} />
            <ActionsCard key={application.version} dossier={dossier} />
          </div>
        </Col>
        <Col xs={24} lg={16} order={screens.lg ? 1 : 2}>
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            <FormSection dossier={dossier} />
            <SourcesSection checks={dossier.external_checks ?? []} />
            <FactorsSection score={dossier.score} />
            <InfoRequestsSection dossier={dossier} />
            <DecisionsSection dossier={dossier} />
            {dossier.history.length ? <HistoryTimeline history={dossier.history} /> : <Empty />}
          </Space>
        </Col>
      </Row>
    </Space>
  )
}
