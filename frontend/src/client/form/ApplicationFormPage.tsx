import { ArrowRightOutlined, CheckCircleFilled, LoadingOutlined, SaveOutlined } from '@ant-design/icons'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Col,
  ConfigProvider,
  Descriptions,
  Form,
  Input,
  InputNumber,
  Row,
  Select,
  Space,
  Switch,
  Tag,
  Typography,
} from 'antd'
import type { FormInstance } from 'antd'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Navigate, useLocation, useNavigate, useParams } from 'react-router-dom'
import { graphitePanel } from '@/app/theme'
import { idempotent } from '@/api/applicationCommands'
import { describeError, toApiError, type ApiError } from '@/api/errors'
import {
  createApplication,
  getGetApplicationQueryKey,
  getListMyApplicationsQueryKey,
  getApplication,
  submitApplication,
  updateApplication,
  useGetApplication,
} from '@/api/generated/endpoints/applications/applications'
import { useGetCompany } from '@/api/generated/endpoints/companies/companies'
import { calculate, useListProducts } from '@/api/generated/endpoints/products/products'
import type { Application, ApplicationForm, Collateral, Goal, Product, ProductCode } from '@/api/generated/model'
import { t } from '@/copy'
import { useAuth } from '@/shared/auth/useAuth'
import { formatDate, formatMonths, formatNumber, formatRub } from '@/shared/format'
import { CountingMachine } from '@/shared/ui/CountingMachine'
import { CountUp } from '@/shared/ui/CountUp'
import { innError } from '@/validators'
import './ApplicationForm.css'

const AUTOSAVE_MS = 800
const COLLATERAL_TYPES: Collateral['type'][] = ['REAL_ESTATE', 'VEHICLES', 'EQUIPMENT', 'OTHER']

/** Значения формы: имена полей совпадают с путями FieldError из API (consents.bki, collateral.type) */
interface FormValues {
  product_code?: ProductCode
  amount_rub?: number
  term_months?: number
  purpose?: string
  declared_monthly_revenue_rub?: number
  current_loans_payment_rub?: number
  has_collateral?: boolean
  collateral?: { type?: Collateral['type']; value_rub?: number }
  consents?: { bki?: boolean; pd?: boolean }
}

/** Что пришло из мастера «Что нужно бизнесу?» */
interface WizardState {
  product_code?: ProductCode
  amount_rub?: number
  term_months?: number
  goal?: Goal
}

function toValues(application?: Partial<Application> & WizardState): FormValues {
  return {
    product_code: application?.product_code,
    amount_rub: application?.amount_rub,
    term_months: application?.term_months,
    purpose: application?.purpose,
    declared_monthly_revenue_rub: application?.declared_monthly_revenue_rub,
    current_loans_payment_rub: application?.current_loans_payment_rub,
    has_collateral: Boolean(application?.collateral),
    collateral: application?.collateral ?? undefined,
    consents: {
      bki: application?.consents?.bki?.given ?? false,
      pd: application?.consents?.pd?.given ?? false,
    },
  }
}

function toPayload(values: FormValues, goal?: Goal): ApplicationForm {
  const collateral =
    values.has_collateral && values.collateral?.type
      ? { type: values.collateral.type, value_rub: values.collateral.value_rub ?? 0 }
      : null
  return {
    product_code: values.product_code,
    amount_rub: values.amount_rub ?? undefined,
    term_months: values.term_months ?? undefined,
    purpose: values.purpose || undefined,
    goal,
    declared_monthly_revenue_rub: values.declared_monthly_revenue_rub ?? undefined,
    current_loans_payment_rub: values.current_loans_payment_rub ?? undefined,
    collateral,
    consents: { bki: { given: Boolean(values.consents?.bki) }, pd: { given: Boolean(values.consents?.pd) } },
  }
}

const money = {
  formatter: (value: string | number | undefined) => `${value ?? ''}`.replace(/\B(?=(\d{3})+(?!\d))/g, ' '),
  parser: (value: string | undefined) => Number((value ?? '').replace(/\D/g, '')),
}

type FieldData<T> = Parameters<FormInstance<T>['setFields']>[0][number]

/** Ошибки сервера → поля формы. COLLATERAL_REQUIRED приходит на `collateral` — показываем у вида залога */
function serverFieldErrors(error: ApiError): FieldData<FormValues>[] {
  // Пути полей приходят строкой с сервера — типизировать их по FormValues заранее нельзя
  return error.fieldErrors.map((f) => ({
    ...f,
    name: (f.name.length === 1 && f.name[0] === 'collateral' ? ['collateral', 'type'] : f.name) as FieldData<FormValues>['name'],
  }))
}

/** Продукты карточками: Form.Item передаёт value и onChange */
function ProductPicker({
  products,
  value,
  onChange,
}: {
  products: Product[]
  value?: ProductCode
  onChange?: (code: ProductCode) => void
}) {
  return (
    <div className="form-products" role="radiogroup">
      {products.map((p) => (
        <button
          key={p.code}
          type="button"
          role="radio"
          aria-checked={value === p.code}
          className="form-product"
          onClick={() => onChange?.(p.code)}
          data-testid={`form-product-${p.code}`}
        >
          <b>{t(`product.${p.code}.name`)}</b>
          <span>{t(`product.${p.code}.short`)}</span>
        </button>
      ))}
    </div>
  )
}

/** Номер раздела и заголовок */
function SectionTitle({ n, children }: { n: number; children: string }) {
  return (
    <div className="form-section-title">
      <span className="eyebrow">{String(n).padStart(2, '0')}</span>
      <span>{children}</span>
    </div>
  )
}

/** Реквизиты компании по ИНН из ЕГРЮЛ/ЕГРИП */
function CompanyBlock({ inn, onInn }: { inn: string; onInn: (value: string) => void }) {
  const error = inn.length >= 10 ? innError(inn) : null
  const valid = inn.length >= 10 && !error
  const company = useGetCompany(inn, { query: { enabled: valid, meta: { silent: true }, retry: false } })

  return (
    <>
      <Form.Item
        label={t('form.inn.label')}
        extra={t('form.inn.hint')}
        validateStatus={error ? 'error' : valid && company.data ? 'success' : undefined}
        help={error ? t(`errors.${error}`) : undefined}
        hasFeedback={valid && company.isFetching}
      >
        <Input
          value={inn}
          onChange={(e) => onInn(e.target.value.replace(/\D/g, '').slice(0, 12))}
          inputMode="numeric"
          maxLength={12}
          size="large"
          className="form-inn"
          data-testid="form-inn"
        />
      </Form.Item>

      {company.error && (
        <Alert type="warning" showIcon style={{ marginBottom: 16 }} message={describeError(toApiError(company.error)).title} />
      )}

      {company.data && (
        <div className="form-company" data-testid="form-company">
          <Space style={{ marginBottom: 12 }} wrap>
            <Tag color="success" icon={<CheckCircleFilled />}>
              {t('form.autofill_badge')}
            </Tag>
            <Typography.Text type="secondary">{t('form.autofill_note')}</Typography.Text>
          </Space>
          <Descriptions layout="vertical" column={{ xs: 1, sm: 2, md: 3 }} size="small" colon={false}>
            <Descriptions.Item label={t('form.company_name.label')}>
              <b>{company.data.name}</b>
            </Descriptions.Item>
            {company.data.ogrn && (
              <Descriptions.Item label={t('form.ogrn.label')}>
                <span className="num">{company.data.ogrn}</span>
              </Descriptions.Item>
            )}
            {company.data.okved_main && (
              <Descriptions.Item label={t('form.okved.label')}>
                <span className="num">{company.data.okved_main}</span>
                {company.data.okved_name && ` · ${company.data.okved_name}`}
              </Descriptions.Item>
            )}
            {company.data.registration_date && (
              <Descriptions.Item label={t('form.registration_date.label')}>
                {formatDate(company.data.registration_date)}
              </Descriptions.Item>
            )}
            {company.data.director && (
              <Descriptions.Item label={t('form.director.label')}>{company.data.director}</Descriptions.Item>
            )}
            {company.data.address && <Descriptions.Item label="Адрес">{company.data.address}</Descriptions.Item>}
          </Descriptions>
        </div>
      )}
    </>
  )
}

/** Сводка справа: продукт, сумма, платёж по калькулятору и статус черновика */
function Summary({
  product,
  amount,
  term,
  number,
  saving,
  savedAt,
}: {
  product?: Product
  amount?: number
  term?: number
  number?: string
  saving: boolean
  savedAt: number | null
}) {
  const ready = Boolean(product && amount && term)
  const calc = useQuery({
    queryKey: ['form-calc', product?.code, amount, term],
    queryFn: ({ signal }) =>
      calculate(product!.code, { amount_rub: amount!, term_months: term! }, undefined, signal),
    enabled: ready,
    meta: { silent: true },
    retry: false,
  })

  return (
    <ConfigProvider theme={graphitePanel}>
      <Card className="hud form-summary">
        <span className="eyebrow">{number ?? 'CR-2026-······'}</span>
        <Typography.Title level={3} style={{ margin: '8px 0 16px' }}>
          {product ? t(`product.${product.code}.name`) : '—'}
        </Typography.Title>
        <div className="form-summary-pay">
          <span className="form-summary-label">{t('result.monthly_payment')}</span>
          <div className="form-summary-main">
            {calc.data ? <CountUp value={calc.data.monthly_payment_rub} format={formatRub} /> : <span className="num">—</span>}
          </div>
        </div>
        <div className="form-summary-row">
          <span className="form-summary-label">Сумма</span>
          <span className="num">{amount ? formatRub(amount) : '—'}</span>
        </div>
        <div className="form-summary-row">
          <span className="form-summary-label">Срок</span>
          <span className="num">{term ? formatMonths(term) : '—'}</span>
        </div>
        <div className="form-summary-save" data-testid="form-autosave">
          {saving ? (
            <>
              <LoadingOutlined /> Сохраняем…
            </>
          ) : savedAt ? (
            <>
              <CheckCircleFilled style={{ color: '#0c7d3f' }} /> {t('form.autosave')}
            </>
          ) : null}
        </div>
      </Card>
    </ConfigProvider>
  )
}

export function ApplicationFormPage() {
  const { id: routeId } = useParams()
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const { session } = useAuth()
  const wizard = (location.state as WizardState | null) ?? undefined

  const existing = useGetApplication(routeId ?? '', { query: { enabled: Boolean(routeId) } })
  const { data: products = [] } = useListProducts()

  const [form] = Form.useForm<FormValues>()
  const [inn, setInn] = useState(session?.me.organization?.inn ?? '')
  const [saving, setSaving] = useState(false)
  const [savedAt, setSavedAt] = useState<number | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState<ApiError | null>(null)

  // Заявка и её версия живут в ref: автосохранение и подача читают самое свежее значение
  const appRef = useRef<Application | undefined>(undefined)
  const timer = useRef<number | undefined>(undefined)
  const inFlight = useRef<Promise<void> | null>(null)
  const dirty = useRef(false)
  const initialised = useRef(false)
  const [application, setApplication] = useState<Application | undefined>(undefined)

  const remember = useCallback(
    (app: Application) => {
      appRef.current = app
      setApplication(app)
      queryClient.setQueryData(getGetApplicationQueryKey(app.id), app)
    },
    [queryClient],
  )

  // Заполнить форму один раз: из черновика или из мастера
  useEffect(() => {
    if (initialised.current) return
    if (routeId && !existing.data) return
    initialised.current = true
    if (existing.data) {
      remember(existing.data)
      form.setFieldsValue(toValues(existing.data))
    } else {
      form.setFieldsValue(toValues(wizard))
    }
  }, [routeId, existing.data, wizard, form, remember])

  const goal = application?.goal ?? wizard?.goal

  /** Сохранить черновик: создать при первом изменении, дальше — PATCH с версией. 409 — перечитать и повторить */
  const save = useCallback(async () => {
    if (inFlight.current) {
      dirty.current = true
      return inFlight.current
    }
    const run = async () => {
      setSaving(true)
      try {
        const payload = toPayload(form.getFieldsValue(true), goal)
        const current = appRef.current
        if (!current) {
          const created = await createApplication(payload, idempotent())
          remember(created)
          void queryClient.invalidateQueries({ queryKey: getListMyApplicationsQueryKey() })
          // Адрес черновика: закрыть вкладку и вернуться можно по ссылке (TS-01, шаг 4)
          navigate(`/applications/${created.id}/edit`, { replace: true })
        } else {
          try {
            remember(await updateApplication(current.id, { ...payload, version: current.version }))
          } catch (error) {
            const apiError = toApiError(error)
            if (!apiError.isConflict) throw apiError
            const fresh = await getApplication(current.id)
            remember(await updateApplication(current.id, { ...payload, version: fresh.version }))
          }
        }
        setSavedAt(Date.now())
      } catch (error) {
        const apiError = toApiError(error)
        if (apiError.isValidation) form.setFields(serverFieldErrors(apiError))
      } finally {
        setSaving(false)
      }
    }
    inFlight.current = run().finally(() => {
      inFlight.current = null
      if (dirty.current) {
        dirty.current = false
        void save()
      }
    })
    return inFlight.current
  }, [form, goal, navigate, queryClient, remember])

  const scheduleSave = () => {
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => void save(), AUTOSAVE_MS)
  }

  useEffect(() => () => window.clearTimeout(timer.current), [])

  const productCode = Form.useWatch('product_code', form)
  const amount = Form.useWatch('amount_rub', form)
  const term = Form.useWatch('term_months', form)
  const hasCollateral = Form.useWatch('has_collateral', form)
  const product = useMemo(() => products.find((p) => p.code === productCode), [products, productCode])
  const needsCollateral = Boolean(product?.collateral_required)

  const orgRole = session?.me.org_role
  const actions = new Set(application?.available_actions ?? [])
  // До создания черновика кнопок с сервера ещё нет — решаем по роли в организации
  const canSubmit = application ? actions.has('SUBMIT') : orgRole !== 'ACCOUNTANT'

  const submit = async () => {
    setSubmitError(null)
    const innCode = innError(inn)
    try {
      await form.validateFields()
    } catch {
      document.querySelector('.ant-form-item-has-error')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      return
    }
    if (innCode) {
      document.querySelector('.form-inn')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      return
    }
    setSubmitting(true)
    try {
      window.clearTimeout(timer.current)
      await save()
      if (inFlight.current) await inFlight.current
      const current = appRef.current
      if (!current) return
      const submitted = await submitApplication(current.id, { version: current.version }, idempotent())
      remember(submitted)
      void queryClient.invalidateQueries({ queryKey: getListMyApplicationsQueryKey() })
      navigate(`/applications/${submitted.id}`, { replace: true, viewTransition: true })
    } catch (error) {
      const apiError = toApiError(error)
      setSubmitError(apiError)
      if (apiError.isValidation) {
        form.setFields(serverFieldErrors(apiError))
        window.setTimeout(
          () => document.querySelector('.ant-form-item-has-error')?.scrollIntoView({ behavior: 'smooth', block: 'center' }),
          50,
        )
      }
    } finally {
      setSubmitting(false)
    }
  }

  // Поданную заявку не редактируют — ведём в карточку со статусом
  if (routeId && existing.data && existing.data.status !== 'DRAFT') {
    return <Navigate to={`/applications/${routeId}`} replace />
  }
  if (routeId && existing.isPending) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', minHeight: 320 }}>
        <CountingMachine />
      </div>
    )
  }

  const amountHint = product
    ? t('form.amount.hint', { min: formatNumber(product.min_amount_rub), max: formatNumber(product.max_amount_rub) })
    : undefined
  const termHint = product ? t('form.term.hint', { min: product.min_term_months, max: product.max_term_months }) : undefined

  return (
    <div className="form-page">
      <div className="form-head">
        <Typography.Title level={1} className="form-title">
          {routeId ? 'Продолжить заявку' : 'Новая заявка'}
        </Typography.Title>
      </div>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={16}>
          <Form<FormValues>
            form={form}
            layout="vertical"
            requiredMark={false}
            size="large"
            onValuesChange={(changed: FormValues) => {
              setSubmitError(null)
              if ('has_collateral' in changed && !changed.has_collateral) form.setFieldValue('collateral', undefined)
              if (changed.product_code) {
                // Залоговый продукт: блок залога сразу открыт; лимиты суммы и срока перепроверяем
                if (products.find((p) => p.code === changed.product_code)?.collateral_required) {
                  form.setFieldValue('has_collateral', true)
                }
                form.validateFields(['amount_rub', 'term_months']).catch(() => undefined)
              }
              scheduleSave()
            }}
          >
            <Card className="form-card">
              <SectionTitle n={1}>Компания</SectionTitle>
              <CompanyBlock inn={inn} onInn={setInn} />
            </Card>

            <Card className="form-card">
              <SectionTitle n={2}>Кредит</SectionTitle>
              <Form.Item name="product_code" rules={[{ required: true, message: t('errors.REQUIRED') }]}>
                <ProductPicker products={products} />
              </Form.Item>

              <Row gutter={16}>
                <Col xs={24} md={14}>
                  <Form.Item
                    name="amount_rub"
                    label={t('form.amount.label')}
                    extra={amountHint}
                    rules={[
                      { required: true, message: t('errors.REQUIRED') },
                      {
                        validator: (_, value?: number) =>
                          !product || !value || (value >= product.min_amount_rub && value <= product.max_amount_rub)
                            ? Promise.resolve()
                            : Promise.reject(
                                new Error(
                                  t('form.amount.error', {
                                    min: formatNumber(product.min_amount_rub),
                                    max: formatNumber(product.max_amount_rub),
                                  }),
                                ),
                              ),
                      },
                    ]}
                  >
                    <InputNumber style={{ width: '100%' }} min={1} controls={false} {...money} data-testid="form-amount" />
                  </Form.Item>
                </Col>
                <Col xs={24} md={10}>
                  <Form.Item
                    name="term_months"
                    label={t('form.term.label')}
                    extra={termHint}
                    rules={[
                      { required: true, message: t('errors.REQUIRED') },
                      {
                        validator: (_, value?: number) =>
                          !product || !value || (value >= product.min_term_months && value <= product.max_term_months)
                            ? Promise.resolve()
                            : Promise.reject(
                                new Error(t('form.term.error', { min: product.min_term_months, max: product.max_term_months })),
                              ),
                      },
                    ]}
                  >
                    <InputNumber style={{ width: '100%' }} min={1} max={600} controls={false} data-testid="form-term" />
                  </Form.Item>
                </Col>
              </Row>

              <Form.Item name="purpose" label={t('form.purpose.label')} extra={t('form.purpose.hint')}>
                <Input.TextArea maxLength={500} showCount autoSize={{ minRows: 2, maxRows: 5 }} data-testid="form-purpose" />
              </Form.Item>

              <Form.Item name="has_collateral" valuePropName="checked" label={t('form.collateral.label')} extra={t('form.collateral.hint')}>
                <Switch disabled={needsCollateral} data-testid="form-collateral-switch" />
              </Form.Item>
              {(hasCollateral || needsCollateral) && (
                <Row gutter={16}>
                  <Col xs={24} md={12}>
                    <Form.Item
                      name={['collateral', 'type']}
                      rules={[{ required: needsCollateral || hasCollateral, message: t('errors.COLLATERAL_REQUIRED') }]}
                    >
                      <Select
                        options={COLLATERAL_TYPES.map((type) => ({ value: type, label: t(`collateral.${type}`) }))}
                        data-testid="form-collateral-type"
                      />
                    </Form.Item>
                  </Col>
                  <Col xs={24} md={12}>
                    <Form.Item name={['collateral', 'value_rub']}>
                      <InputNumber style={{ width: '100%' }} min={0} controls={false} {...money} data-testid="form-collateral-value" />
                    </Form.Item>
                  </Col>
                </Row>
              )}
            </Card>

            <Card className="form-card">
              <SectionTitle n={3}>Финансы</SectionTitle>
              <Row gutter={16}>
                <Col xs={24} md={12}>
                  <Form.Item
                    name="declared_monthly_revenue_rub"
                    label={t('form.declared_monthly_revenue.label')}
                    extra={t('form.declared_monthly_revenue.hint')}
                    rules={[{ required: true, message: t('errors.REQUIRED') }]}
                  >
                    <InputNumber style={{ width: '100%' }} min={0} controls={false} {...money} data-testid="form-revenue" />
                  </Form.Item>
                </Col>
                <Col xs={24} md={12}>
                  <Form.Item
                    name="current_loans_payment_rub"
                    label={t('form.current_loans_payment.label')}
                    extra={t('form.current_loans_payment.hint')}
                    rules={[{ required: true, message: t('errors.REQUIRED') }]}
                  >
                    <InputNumber style={{ width: '100%' }} min={0} controls={false} {...money} data-testid="form-loans" />
                  </Form.Item>
                </Col>
              </Row>
            </Card>

            <Card className="form-card">
              <SectionTitle n={4}>Согласия</SectionTitle>
              <Typography.Paragraph type="secondary">{t('form.consent_bki.text')}</Typography.Paragraph>
              <Form.Item
                name={['consents', 'bki']}
                valuePropName="checked"
                rules={[
                  {
                    validator: (_, value?: boolean) =>
                      value ? Promise.resolve() : Promise.reject(new Error(t('form.consent_bki.error'))),
                  },
                ]}
              >
                <Checkbox data-testid="form-consent-bki">{t('form.consent_bki.label')}</Checkbox>
              </Form.Item>
              <Form.Item name={['consents', 'pd']} valuePropName="checked" style={{ marginBottom: 0 }}>
                <Checkbox data-testid="form-consent-pd">{t('form.consent_pd.label')}</Checkbox>
              </Form.Item>
            </Card>

            {submitError && !submitError.isValidation && (
              <Alert type="error" showIcon style={{ marginBottom: 16 }} message={describeError(submitError).title} />
            )}
            {submitError?.isValidation && (
              <Alert type="error" showIcon style={{ marginBottom: 16 }} message={t('errors.VALIDATION_ERROR')} />
            )}

            <div className="form-actions">
              <Button icon={<SaveOutlined />} onClick={() => void save()} loading={saving && !submitting} data-testid="form-save">
                {t('form.save_draft')}
              </Button>
              {canSubmit ? (
                <Button
                  type="primary"
                  icon={<ArrowRightOutlined />}
                  iconPosition="end"
                  loading={submitting}
                  onClick={() => void submit()}
                  data-testid="form-submit"
                >
                  {t('form.submit')}
                </Button>
              ) : (
                orgRole && <Alert type="info" showIcon message={t(`org_role.${orgRole}.text`)} />
              )}
            </div>
          </Form>
        </Col>

        <Col xs={24} lg={8}>
          <div className="form-aside">
            <Summary
              product={product}
              amount={amount ?? undefined}
              term={term ?? undefined}
              number={application?.number}
              saving={saving}
              savedAt={savedAt}
            />
          </div>
        </Col>
      </Row>
    </div>
  )
}
