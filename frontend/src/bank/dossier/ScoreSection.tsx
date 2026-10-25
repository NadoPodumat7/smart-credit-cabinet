import { Card, ConfigProvider, Tag, Typography } from 'antd'
import type { Decision, FactorContribution, ScoreResult } from '@/api/generated/model'
import { graphitePanel } from '@/app/theme'
import { t } from '@/copy'
import { formatNumber, formatPercent, formatRub } from '@/shared/format'
import { GradeBadge } from '../ui'
import { reasonText, valueText } from './text'

// Доли показываем процентами, деньги — рублями, остальное как есть
const SHARE = new Set(['debt_load', 'turnover_mismatch', 'lawsuits_to_revenue'])
const MONEY = new Set(['avg_monthly_turnover_rub', 'tax_debt_rub'])

function factorValue({ factor, value }: FactorContribution) {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'number') {
    if (SHARE.has(factor)) return formatPercent(value * 100)
    if (MONEY.has(factor)) return formatRub(value)
    if (factor === 'business_age_months') return `${formatNumber(value)} мес.`
    return formatNumber(value)
  }
  return valueText(value)
}

function FactorRow({ factor }: { factor: FactorContribution }) {
  const max = factor.max_points ?? factor.points
  const share = max > 0 ? Math.max(0, factor.points) / max : 0
  return (
    <div className={`factor ${factor.reason_code ? 'factor-bad' : ''}`} data-testid={`dossier-factor-${factor.factor}`}>
      <div className="factor-head">
        <span title={t(`score_factors.${factor.factor}.hint`)}>{t(`score_factors.${factor.factor}.label`)}</span>
        <span className="num factor-points">
          {factor.points}
          <span className="factor-max"> / {max}</span>
        </span>
      </div>
      <div className="factor-bar">
        <span style={{ width: `${share * 100}%` }} />
      </div>
      <div className="factor-foot">
        <span className="num">{factorValue(factor)}</span>
        {factor.reason_code && <span className="factor-reason">{reasonText(factor.reason_code)}</span>}
      </div>
    </div>
  )
}

/** Итог движка: рейтинг, балл, PD и что он предлагал. Графитовая панель — главный блок досье */
export function ScorePanel({
  score,
  recommendation,
  decisions = [],
}: {
  score?: ScoreResult | null
  recommendation?: Decision | null
  decisions?: Decision[]
}) {
  const max = score?.factors?.reduce((sum, f) => sum + (f.max_points ?? 0), 0) || 500
  // При стоп-факторе движок сразу отказывает, без рекомендации: стоп-факторы — в последнем решении
  const latest = decisions[decisions.length - 1]
  const stops = recommendation?.stop_factors?.length ? recommendation.stop_factors : (latest?.stop_factors ?? [])
  return (
    <ConfigProvider theme={graphitePanel}>
      <Card className="hud status-panel" data-testid="dossier-score">
        <div className="eyebrow">Оценка движка</div>
        {score && !score.skipped ? (
          <div className="score-main">
            <GradeBadge grade={score.grade} size={64} />
            <div>
              <div className="score-value num">
                {score.score}
                <span className="score-max"> / {max}</span>
              </div>
              <Typography.Text type="secondary" className="num">
                PD {formatPercent(score.pd * 100)} · {score.model_version}
              </Typography.Text>
            </div>
          </div>
        ) : (
          <Typography.Title level={4} style={{ margin: '12px 0' }}>
            {score?.skipped ? 'Скоринг пропущен из-за стоп-фактора' : 'Скоринга ещё нет'}
          </Typography.Title>
        )}

        {stops.length > 0 && (
          <div style={{ marginTop: 12 }}>
            {stops.map((code) => (
              <Tag key={code} color="error" className="tag-wrap">
                Стоп-фактор: {reasonText(code)}
              </Tag>
            ))}
          </div>
        )}

        {recommendation && (
          <div className="score-reco" data-testid="dossier-recommendation">
            <Typography.Text type="secondary">Рекомендация движка</Typography.Text>
            <div className="score-reco-outcome">{t(`status_bank.${recommendation.outcome}`)}</div>
            {recommendation.reason_codes.map((code) => (
              <div key={code} className="score-reco-reason">
                {reasonText(code)}
              </div>
            ))}
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Политика {recommendation.policy_version}
            </Typography.Text>
          </div>
        )}

        {score?.challenger && !score.challenger.skipped && (
          <Typography.Paragraph type="secondary" style={{ margin: '12px 0 0', fontSize: 12 }}>
            Challenger {score.challenger.model_version}: рейтинг {score.challenger.grade}, PD{' '}
            {formatPercent(score.challenger.pd * 100)} — для сравнения, на решение не влияет
          </Typography.Paragraph>
        )}
      </Card>
    </ConfigProvider>
  )
}

/** Вклад факторов: сколько баллов дал каждый признак из максимума. Красным — те, что снизили оценку */
export function FactorsSection({ score }: { score?: ScoreResult | null }) {
  const factors = score?.factors ?? []
  return (
    <Card title="Вклад факторов" data-testid="dossier-factors">
      {factors.length === 0 ? (
        <Typography.Text type="secondary">
          {score?.skipped ? 'Скоринг не выполнялся: сработал стоп-фактор' : 'Факторы появятся после скоринга'}
        </Typography.Text>
      ) : (
        <div className="factor-grid">
          {factors.map((factor) => (
            <FactorRow key={factor.factor} factor={factor} />
          ))}
        </div>
      )}
    </Card>
  )
}
