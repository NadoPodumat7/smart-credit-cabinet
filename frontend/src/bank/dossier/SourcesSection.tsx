import { Card, Tag, Typography } from 'antd'
import type { ExternalCheck, ExternalCheckStatus } from '@/api/generated/model'
import { t } from '@/copy'
import { formatDate, formatNumber, formatRub } from '@/shared/format'
import { valueText } from './text'

const STATUS_COLOR: Record<ExternalCheckStatus, string> = {
  OK: 'success',
  PENDING: 'processing',
  ERROR: 'error',
  SKIPPED: 'default',
}

// Порядок как в конвейере: сначала реестры, потом бюро и проверки
const ORDER = ['EGRUL', 'PB', 'BKI', 'FSSP', 'KAD', 'EFRSB', 'SANCTIONS', 'TURNOVER']

type Fact = { label: string; value: string; bad?: boolean }

const yesNo = (value: unknown) => (value ? 'да' : 'нет')
const money = (value: unknown) => (typeof value === 'number' ? formatRub(value) : '—')

// Главные факты каждого источника. Подписи пока здесь — передать капитану в ru.json
function facts(check: ExternalCheck): Fact[] {
  const d = (check.data ?? {}) as Record<string, unknown>
  switch (check.source) {
    case 'EGRUL':
      return [
        { label: 'Статус', value: valueText(d.status), bad: d.status !== undefined && d.status !== 'ACTIVE' },
        { label: 'Регистрация', value: typeof d.registration_date === 'string' ? formatDate(d.registration_date) : '—' },
        { label: 'ОКВЭД', value: [d.okved, d.okved_risk && `риск ${valueText(d.okved_risk)}`].filter(Boolean).join(', ') || '—' },
        { label: 'Руководитель', value: String(d.director ?? '—') },
      ]
    case 'PB':
      return [
        { label: 'Налоговая задолженность', value: money(d.tax_debt), bad: Number(d.tax_debt) > 0 },
        { label: 'Массовый адрес', value: yesNo(d.mass_address), bad: Boolean(d.mass_address) },
        { label: 'Массовый руководитель', value: yesNo(d.mass_director), bad: Boolean(d.mass_director) },
        { label: 'Недостоверные сведения', value: yesNo(d.unreliable), bad: Boolean(d.unreliable) },
      ]
    case 'BKI':
      return [
        { label: 'История', value: valueText(d.history), bad: d.history !== undefined && d.history !== 'CLEAN' },
        { label: 'Платежи по кредитам', value: money(d.current_monthly_payments) },
        { label: 'Макс. просрочка', value: d.overdue_days_max !== undefined ? `${formatNumber(Number(d.overdue_days_max))} дн.` : '—', bad: Number(d.overdue_days_max) > 0 },
        { label: 'Запросов за 30 дней', value: String(d.requests_30d ?? '—'), bad: Number(d.requests_30d) > 5 },
      ]
    case 'FSSP':
      return [{ label: 'Производств', value: String(d.proceedings ?? '—'), bad: Number(d.proceedings) > 0 }]
    case 'KAD':
      return [{ label: 'Иски к компании', value: money(d.claims_sum), bad: Number(d.claims_sum) > 0 }]
    case 'EFRSB':
      return [{ label: 'Сведения о банкротстве', value: yesNo(d.records), bad: Boolean(d.records) }]
    case 'SANCTIONS':
      return [{ label: 'Совпадение со стоп-листом', value: yesNo(d.hit), bad: Boolean(d.hit) }]
    case 'TURNOVER':
      return [
        { label: 'Среднемесячный оборот', value: money(d.avg_monthly) },
        { label: 'Месяцев в расчёте', value: String(d.months_analyzed ?? '—') },
      ]
    default:
      return []
  }
}

function SourceCard({ check }: { check: ExternalCheck }) {
  const items = check.status === 'OK' ? facts(check) : []
  return (
    <div className={`source-card source-${check.status}`} data-testid={`dossier-source-${check.source}`}>
      <div className="source-head">
        <div>
          <Typography.Text strong>{t(`sources.${check.source}.name`)}</Typography.Text>
          <div className="source-what">{t(`sources.${check.source}.what`)}</div>
        </div>
        <Tag color={STATUS_COLOR[check.status]} style={{ marginInlineEnd: 0 }}>
          {t(`source_check.${check.status}`)}
        </Tag>
      </div>
      {items.length > 0 && (
        <dl className="source-facts">
          {items.map((f) => (
            <div key={f.label} className={f.bad ? 'fact-bad' : undefined}>
              <dt>{f.label}</dt>
              <dd className="num">{f.value}</dd>
            </div>
          ))}
        </dl>
      )}
      {check.status === 'ERROR' && (
        <Typography.Text type="danger" style={{ fontSize: 13 }}>
          {check.error ?? t('source_check.ERROR')}
        </Typography.Text>
      )}
      <div className="source-meta num">
        {check.circuit_breaker && check.circuit_breaker !== 'CLOSED' && (
          <span className="source-breaker">{t(`circuit_breaker.${check.circuit_breaker}`)}</span>
        )}
        {check.attempts !== undefined && <span>попыток {check.attempts}</span>}
        {check.latency_ms !== undefined && <span>{formatNumber(check.latency_ms)} мс</span>}
      </div>
    </div>
  )
}

/** Ответы 8 внешних источников: статус, главные факты, попытки и состояние circuit breaker */
export function SourcesSection({ checks }: { checks: ExternalCheck[] }) {
  const sorted = [...checks].sort((a, b) => ORDER.indexOf(a.source) - ORDER.indexOf(b.source))
  const ok = checks.filter((c) => c.status === 'OK').length
  return (
    <Card
      title="Внешние источники"
      extra={<span className="num">{ok} из {checks.length || ORDER.length} получено</span>}
      data-testid="dossier-sources"
    >
      {sorted.length === 0 ? (
        <Typography.Text type="secondary">Конвейер ещё не обращался к источникам</Typography.Text>
      ) : (
        <div className="source-grid">
          {sorted.map((check) => (
            <SourceCard key={check.source} check={check} />
          ))}
        </div>
      )}
    </Card>
  )
}
