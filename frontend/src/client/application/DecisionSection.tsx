import { CheckCircleOutlined, RobotOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Col, Collapse, Descriptions, Popconfirm, Row, Space, Tag, Typography } from 'antd'
import { idempotent, useApplicationCommand } from '@/api/applicationCommands'
import { acceptOffer, declineOffers } from '@/api/generated/endpoints/offers/offers'
import type { Application, Offer } from '@/api/generated/model'
import { t } from '@/copy'
import { formatDate, formatMonths, formatPercent, formatRub } from '@/shared/format'
import { useAuth } from '@/shared/auth/useAuth'
import { CountUp } from '@/shared/ui/CountUp'
import { ScheduleTable } from '@/shared/ui/ScheduleTable'

const OFFER_STATUSES = new Set(['APPROVED', 'COUNTER_OFFER'])

function OfferCard({
  offer,
  canAccept,
  accepting,
  onAccept,
}: {
  offer: Offer
  canAccept: boolean
  accepting: boolean
  onAccept: () => void
}) {
  const active = (offer.status ?? 'ACTIVE') === 'ACTIVE'
  return (
    <Card
      className={active ? 'hud offer-card' : 'offer-card offer-card-off'}
      style={{ height: '100%' }}
      title={
        <Space wrap>
          {t(`alternatives.${offer.kind}.title`)}
          {offer.umbrella_guarantee && <Tag color="blue">Поручительство МСП</Tag>}
        </Space>
      }
      data-testid={`offer-${offer.kind}`}
    >
      <Typography.Paragraph type="secondary">{t(`alternatives.${offer.kind}.text`)}</Typography.Paragraph>
      {/* Платёж в месяц — главное число для сравнения вариантов, крупно и «докручивается» */}
      <div className="offer-payment-box">
        <Typography.Text type="secondary" style={{ fontSize: 13 }}>
          {t('result.monthly_payment')}
        </Typography.Text>
        <div className="offer-payment">
          <CountUp value={offer.monthly_payment_rub} format={formatRub} />
        </div>
      </div>
      <Descriptions column={1} size="small" colon={false}>
        <Descriptions.Item label="Продукт">{t(`product.${offer.product_code}.name`)}</Descriptions.Item>
        <Descriptions.Item label="Сумма">
          <Typography.Text strong className="num">
            {formatRub(offer.amount_rub)}
          </Typography.Text>
        </Descriptions.Item>
        <Descriptions.Item label="Срок">{formatMonths(offer.term_months)}</Descriptions.Item>
        <Descriptions.Item label={t('result.rate')}>
          <span className="num">{formatPercent(offer.rate_pct)}</span>
        </Descriptions.Item>
        <Descriptions.Item label={t('result.overpayment')}>
          <span className="num">{formatRub(offer.overpayment_rub)}</span>
        </Descriptions.Item>
        <Descriptions.Item label="Действует до">{formatDate(offer.expires_at)}</Descriptions.Item>
      </Descriptions>
      {offer.schedule?.length ? (
        <Collapse
          ghost
          size="small"
          items={[
            { key: 'schedule', label: t('result.schedule'), children: <ScheduleTable schedule={offer.schedule} /> },
          ]}
        />
      ) : null}
      {canAccept && active && (
        <Button type="primary" block size="large" loading={accepting} onClick={onAccept} style={{ marginTop: 12 }}>
          {t('result.accept')}
        </Button>
      )}
      {!active && <Tag style={{ marginTop: 12 }}>{offer.status === 'EXPIRED' ? 'Срок истёк' : 'Недоступно'}</Tag>}
    </Card>
  )
}

/** Причины решения: текст LLM, если он пришёл, иначе тексты reason codes из ru.json */
function WhySection({ application }: { application: Application }) {
  const decision = application.decision!
  const rejected = application.status === 'REJECTED'
  // Одобрено без замечаний и без текста LLM — объяснять нечего, пустую карточку не показываем
  if (!decision.explanation && decision.reason_codes.length === 0) return null

  return (
    <Card title={t('result.why_title')} className="why-card">
      {decision.explanation ? (
        <>
          <Typography.Paragraph data-testid="decision-explanation" style={{ whiteSpace: 'pre-line', fontSize: 16, lineHeight: 1.6 }}>
            {decision.explanation}
          </Typography.Paragraph>
          <Typography.Text type="secondary">
            <RobotOutlined /> {t('result.llm_disclaimer')}
          </Typography.Text>
        </>
      ) : (
        <ul style={{ paddingLeft: 20, margin: 0 }}>
          {decision.reason_codes.map((code) => (
            <li key={code}>{t(`reason_codes.${code}.client`)}</li>
          ))}
        </ul>
      )}

      {/* При отказе — что делать с каждой причиной, это главный смысл экрана */}
      {rejected && decision.reason_codes.length > 0 && (
        <>
          <Typography.Title level={4} style={{ marginTop: 24 }}>
            {t('result.what_to_do_title')}
          </Typography.Title>
          <Space direction="vertical">
            {decision.reason_codes.map((code) => (
              <Typography.Text key={code}>
                <CheckCircleOutlined style={{ color: '#0c7d3f', marginRight: 8 }} />
                {t(`reason_codes.${code}.advice`)}
              </Typography.Text>
            ))}
          </Space>
        </>
      )}
    </Card>
  )
}

/** Решение по заявке: варианты с кнопкой «Принять», отказ от всех и «Почему такое решение» */
export function DecisionSection({ application }: { application: Application }) {
  const { session } = useAuth()
  const { id, version, decision } = application
  const actions = new Set(application.available_actions ?? [])

  const accept = useApplicationCommand(id, (offerId: string) =>
    acceptOffer(id, offerId, { version }, idempotent()),
  )
  const decline = useApplicationCommand(id, () => declineOffers(id, { version }))

  if (!decision) return null
  const offers = OFFER_STATUSES.has(application.status) ? (decision.offers ?? []) : []
  const canAccept = actions.has('ACCEPT_OFFER')
  const orgRole = session?.me.org_role

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      {offers.length > 0 && (
        <Card
          title={application.status === 'COUNTER_OFFER' ? t('result.alternatives_title') : t('result.conditions_title')}
        >
          {/* Кнопки нет у бухгалтера и уполномоченного — объясняем почему, а не прячем молча */}
          {!canAccept && orgRole && orgRole !== 'OWNER' && (
            <Alert type="info" showIcon style={{ marginBottom: 16 }} message={t(`org_role.${orgRole}.text`)} />
          )}
          <Row gutter={[16, 16]}>
            {offers.map((offer) => (
              <Col xs={24} md={offers.length > 1 ? 8 : 12} key={offer.id}>
                <OfferCard
                  offer={offer}
                  canAccept={canAccept}
                  accepting={accept.isPending && accept.variables === offer.id}
                  onAccept={() => accept.mutate(offer.id)}
                />
              </Col>
            ))}
          </Row>
          {actions.has('DECLINE_OFFERS') && (
            <Popconfirm
              title="Отказаться от всех вариантов?"
              description="Заявка закроется. Новую можно подать в любой момент."
              okText={t('result.decline')}
              cancelText="Назад"
              onConfirm={() => decline.mutate(undefined)}
            >
              <Button style={{ marginTop: 16 }} loading={decline.isPending} disabled={accept.isPending}>
                {t('result.decline')}
              </Button>
            </Popconfirm>
          )}
        </Card>
      )}

      <WhySection application={application} />
    </Space>
  )
}
