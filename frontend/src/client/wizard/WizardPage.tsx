import {
  AppstoreOutlined,
  ArrowLeftOutlined,
  ArrowRightOutlined,
  CloseCircleOutlined,
  QuestionCircleOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
  ShoppingCartOutlined,
  SwapOutlined,
  ToolOutlined,
} from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import { Button, Card, ConfigProvider, Grid, InputNumber, Slider, Space, Typography } from 'antd'
import { useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { graphitePanel } from '@/app/theme'
import { calculate, useListProducts } from '@/api/generated/endpoints/products/products'
import type { Goal } from '@/api/generated/model'
import { Collage } from '@/shared/illustrations/Collage'
import { t } from '@/copy'
import { formatMonths, formatPercent, formatRub } from '@/shared/format'
import { CountingMachine } from '@/shared/ui/CountingMachine'
import { CountUp } from '@/shared/ui/CountUp'
import { recommend, type Answers, type Collateral } from './recommend'
import './Wizard.css'

const STEPS = 4

const GOALS: { id: Goal; icon: ReactNode }[] = [
  { id: 'cash_gap', icon: <SwapOutlined /> },
  { id: 'working', icon: <ShoppingCartOutlined /> },
  { id: 'equipment', icon: <ToolOutlined /> },
  { id: 'other', icon: <AppstoreOutlined /> },
]

const COLLATERAL: { id: Collateral; icon: ReactNode }[] = [
  { id: 'yes', icon: <SafetyCertificateOutlined /> },
  { id: 'no', icon: <CloseCircleOutlined /> },
  { id: 'unknown', icon: <QuestionCircleOutlined /> },
]

// Быстрые суммы: в мастере человек прикидывает, а не считает до рубля
const AMOUNT_PRESETS = [500_000, 1_000_000, 3_000_000, 10_000_000]
const TERM_MARKS = { 3: '3', 12: '12', 24: '24', 36: '36', 60: '60' }

/** Карточка-ответ: иконка, текст; выбранная — графитовая с красной иконкой, как в макете 02 */
function Choice({
  icon,
  label,
  checked,
  onPick,
  testId,
}: {
  icon: ReactNode
  label: string
  checked: boolean
  onPick: () => void
  testId: string
}) {
  return (
    <button type="button" role="radio" aria-checked={checked} className="choice" onClick={onPick} data-testid={testId}>
      <span className="choice-icon">{icon}</span>
      <span className="choice-label">{label}</span>
    </button>
  )
}

/** Шаг N из 4 и четыре полоски прогресса */
function Progress({ step }: { step: number }) {
  return (
    <div className="wizard-progress">
      <span className="eyebrow">Шаг {Math.min(step + 1, STEPS)} из {STEPS}</span>
      <div className="wizard-bars">
        {Array.from({ length: STEPS }, (_, i) => (
          <span key={i} className={i <= step ? 'wizard-bar wizard-bar-on' : 'wizard-bar'} />
        ))}
      </div>
    </div>
  )
}

/** Итог мастера: продукт, почему он и платёж по калькулятору банка */
function Result({ answers, onRestart }: { answers: Answers; onRestart: () => void }) {
  const navigate = useNavigate()
  const screens = Grid.useBreakpoint()
  const { data: products = [], isPending } = useListProducts()
  const pick = recommend(products, answers)
  const calc = useQuery({
    queryKey: ['wizard-calc', pick?.product.code, pick?.amount, pick?.term],
    queryFn: ({ signal }) =>
      calculate(pick!.product.code, { amount_rub: pick!.amount, term_months: pick!.term }, undefined, signal),
    enabled: Boolean(pick),
    meta: { silent: true },
  })

  if (isPending || !pick) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', minHeight: 280 }}>
        <CountingMachine />
      </div>
    )
  }

  const { product } = pick
  return (
    <ConfigProvider theme={graphitePanel}>
      <Card className="hud wizard-result" styles={{ body: { padding: screens.md ? 36 : 22 } }} data-testid="wizard-result">
        <div className="wizard-result-art">
          <Collage scene="target" backdrop />
        </div>
        <span className="eyebrow">{product.code}</span>
        <Typography.Title level={2} className="scanin wizard-result-title">
          {t('wizard.result_title', { product: t(`product.${product.code}.name`) })}
        </Typography.Title>
        <Typography.Paragraph style={{ fontSize: 17, opacity: 0.85, maxWidth: 640 }}>
          {t('wizard.result_why', { reason: t(`product.${product.code}.for`) })}
        </Typography.Paragraph>

        <div className="wizard-figures">
          <div>
            <span className="wizard-figure-label">{t('result.monthly_payment')}</span>
            <div className="wizard-figure-main">
              {calc.data ? <CountUp value={calc.data.monthly_payment_rub} format={formatRub} /> : <span className="num">—</span>}
            </div>
          </div>
          <div>
            <span className="wizard-figure-label">Сумма</span>
            <div className="wizard-figure num">{formatRub(pick.amount)}</div>
          </div>
          <div>
            <span className="wizard-figure-label">Срок</span>
            <div className="wizard-figure num">{formatMonths(pick.term)}</div>
          </div>
          <div>
            <span className="wizard-figure-label">{t('result.rate')}</span>
            <div className="wizard-figure num">{calc.data ? formatPercent(calc.data.rate_pct) : '—'}</div>
          </div>
        </div>

        <Space wrap size="middle" style={{ marginTop: 28 }}>
          <Button
            type="primary"
            size="large"
            icon={<ArrowRightOutlined />}
            iconPosition="end"
            data-testid="wizard-apply"
            onClick={() =>
              navigate('/applications/new', {
                viewTransition: true,
                state: { product_code: product.code, amount_rub: pick.amount, term_months: pick.term, goal: answers.goal },
              })
            }
          >
            Подать заявку
          </Button>
          <Button size="large" icon={<ReloadOutlined />} onClick={onRestart} data-testid="wizard-restart">
            Пройти заново
          </Button>
        </Space>
      </Card>
    </ConfigProvider>
  )
}

export function WizardPage() {
  const screens = Grid.useBreakpoint()
  const [step, setStep] = useState(0)
  const [goal, setGoal] = useState<Goal | null>(null)
  const [amount, setAmount] = useState<number>(3_000_000)
  const [term, setTerm] = useState<number>(24)
  const [collateral, setCollateral] = useState<Collateral | null>(null)

  const canNext = [goal !== null, amount > 0, term > 0, collateral !== null][step] ?? false
  const next = () => setStep((s) => s + 1)
  // Выбор карточки сразу ведёт дальше — меньше кликов; «Назад» всегда рядом
  const pickAndNext = <T,>(set: (value: T) => void) => (value: T) => {
    set(value)
    window.setTimeout(next, 180)
  }

  const questions = [
    { key: 'q_goal', hint: t('wizard.subtitle') },
    { key: 'q_amount', hint: t('wizard.q_amount.hint') },
    { key: 'q_term', hint: t('wizard.q_term.hint') },
    { key: 'q_collateral', hint: t('wizard.q_collateral.hint') },
  ]

  if (step >= STEPS && goal && collateral) {
    return (
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <Progress step={STEPS} />
        <Result
          answers={{ goal, amount, term, collateral }}
          onRestart={() => {
            setStep(0)
            setGoal(null)
            setCollateral(null)
          }}
        />
      </Space>
    )
  }

  const question = questions[step]
  return (
    <div className="wizard">
      <Progress step={step} />
      {/* key по шагу: каждый вопрос въезжает заново */}
      <div key={step} className="wizard-step">
        {/* Вырезка-цель у первого вопроса: мастер подбирает продукт */}
        {step === 0 && screens.md && (
          <div className="wizard-head-art">
            <Collage scene="target" />
          </div>
        )}
        <Typography.Title level={1} className="wizard-title" style={{ fontSize: screens.md ? 44 : 30 }}>
          {step === 0 ? t('wizard.title') : t(`wizard.${question.key}.label`)}
        </Typography.Title>
        <Typography.Paragraph className="wizard-hint">{question.hint}</Typography.Paragraph>
        {step === 0 && <div className="wizard-question">{t('wizard.q_goal.label')}</div>}

        {step === 0 && (
          <div role="radiogroup" className="choices">
            {GOALS.map((g) => (
              <Choice
                key={g.id}
                icon={g.icon}
                label={t(`wizard.q_goal.options.${g.id}`)}
                checked={goal === g.id}
                onPick={() => pickAndNext(setGoal)(g.id)}
                testId={`wizard-goal-${g.id}`}
              />
            ))}
          </div>
        )}

        {step === 1 && (
          <Card className="hud">
            <InputNumber
              className="wizard-amount"
              value={amount}
              min={10_000}
              max={500_000_000}
              step={100_000}
              controls={false}
              formatter={(value) => `${value ?? ''}`.replace(/\B(?=(\d{3})+(?!\d))/g, ' ')}
              parser={(value) => Number((value ?? '').replace(/\D/g, ''))}
              onChange={(value) => setAmount(Number(value ?? 0))}
              addonAfter="₽"
              data-testid="wizard-amount"
            />
            <Space wrap style={{ marginTop: 16 }}>
              {AMOUNT_PRESETS.map((preset) => (
                <Button key={preset} onClick={() => setAmount(preset)} type={amount === preset ? 'primary' : 'default'}>
                  <span className="num">{formatRub(preset)}</span>
                </Button>
              ))}
            </Space>
          </Card>
        )}

        {step === 2 && (
          <Card className="hud">
            <div className="wizard-term num" data-testid="wizard-term">
              {formatMonths(term)}
            </div>
            <Slider min={1} max={60} value={term} onChange={setTerm} marks={TERM_MARKS} tooltip={{ open: false }} />
          </Card>
        )}

        {step === 3 && (
          <div role="radiogroup" className="choices choices-3">
            {COLLATERAL.map((c) => (
              <Choice
                key={c.id}
                icon={c.icon}
                label={t(`wizard.q_collateral.options.${c.id}`)}
                checked={collateral === c.id}
                onPick={() => pickAndNext(setCollateral)(c.id)}
                testId={`wizard-collateral-${c.id}`}
              />
            ))}
          </div>
        )}
      </div>

      <div className="wizard-nav">
        <Button size="large" icon={<ArrowLeftOutlined />} disabled={step === 0} onClick={() => setStep((s) => s - 1)} data-testid="wizard-back">
          Назад
        </Button>
        <Button
          type="primary"
          size="large"
          icon={<ArrowRightOutlined />}
          iconPosition="end"
          disabled={!canNext}
          onClick={next}
          data-testid="wizard-next"
        >
          Дальше
        </Button>
      </div>
    </div>
  )
}
