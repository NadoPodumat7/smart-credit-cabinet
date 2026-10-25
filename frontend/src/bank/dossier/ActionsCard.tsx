import { DeleteOutlined, PlusOutlined } from '@ant-design/icons'
import ru from '@copy/ru.json'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Card, Checkbox, Form, Input, InputNumber, Modal, Select, Space, Typography } from 'antd'
import { useState } from 'react'
import { idempotent } from '@/api/applicationCommands'
import type { ApiError } from '@/api/errors'
import {
  assignApplication,
  createInfoRequest,
  decideManually,
  getGetDossierQueryKey,
  getGetQueueQueryKey,
  releaseApplication,
} from '@/api/generated/endpoints/bank/bank'
import { useListProducts } from '@/api/generated/endpoints/products/products'
import type { AlternativeKind, Dossier, InfoRequestCreate, OfferDraft, ProductCode } from '@/api/generated/model'
import { t } from '@/copy'
import { notifySuccess } from '@/shared/feedback'
import { formatMonths, formatRub } from '@/shared/format'
import { reasonText } from './text'

type Outcome = 'APPROVED' | 'COUNTER_OFFER' | 'REJECTED'

const OUTCOMES: { value: Outcome; label: string }[] = [
  { value: 'APPROVED', label: 'Одобрить' },
  { value: 'COUNTER_OFFER', label: 'Другие условия' },
  { value: 'REJECTED', label: 'Отказать' },
]

const KINDS: AlternativeKind[] = ['REQUESTED', 'SMALLER_AMOUNT', 'LONGER_TERM', 'OTHER_PRODUCT', 'UMBRELLA_MSP']

const codes = (section: Record<string, unknown>) => Object.keys(section).filter((key) => !key.startsWith('_'))
const REASON_CODES = codes(ru.reason_codes)
const WHAT_CODES = codes(ru.info_request.what)

/**
 * Команда андеррайтера. Сервер отвечает досье целиком — кладём его в кэш сразу.
 * На 409 (заявку взял другой, устарела версия) перечитываем досье: кнопки пересоберутся.
 */
function useDossierCommand<TVars>(id: string, command: (vars: TVars) => Promise<unknown>) {
  const queryClient = useQueryClient()
  return useMutation<unknown, ApiError, TVars>({
    mutationFn: command,
    onSuccess: (result) => {
      if (result && typeof result === 'object' && 'application' in result) {
        queryClient.setQueryData(getGetDossierQueryKey(id), result as Dossier)
      }
      void queryClient.invalidateQueries({ queryKey: getGetDossierQueryKey(id) })
      void queryClient.invalidateQueries({ queryKey: getGetQueueQueryKey() })
    },
    onError: (error) => {
      if (error.isConflict) void queryClient.invalidateQueries({ queryKey: getGetDossierQueryKey(id) })
    },
  })
}

/** Стартовые варианты: что предлагал движок, иначе — то, что просил клиент */
function initialOffers(dossier: Dossier): OfferDraft[] {
  const fromEngine = dossier.recommendation?.offers ?? []
  if (fromEngine.length) {
    return fromEngine.map((o) => ({
      kind: o.kind,
      product_code: o.product_code,
      amount_rub: o.amount_rub,
      term_months: o.term_months,
      umbrella_guarantee: o.umbrella_guarantee,
    }))
  }
  const app = dossier.application
  if (!app.product_code || !app.amount_rub || !app.term_months) return []
  return [{ kind: 'REQUESTED', product_code: app.product_code, amount_rub: app.amount_rub, term_months: app.term_months }]
}

/** Переключатель исхода: обычные кнопки, чтобы data-testid висел на кликабельном элементе */
function OutcomeSwitch({ value, onChange }: { value?: Outcome; onChange?: (value: Outcome) => void }) {
  return (
    <div className="outcome-switch" role="radiogroup">
      {OUTCOMES.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          className={`outcome-option outcome-${o.value}`}
          onClick={() => onChange?.(o.value)}
          data-testid={`decision-outcome-${o.value}`}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

type DecisionValues = { outcome: Outcome; comment: string; reason_codes?: string[]; offers?: OfferDraft[] }

function DecisionForm({ dossier }: { dossier: Dossier }) {
  const { application } = dossier
  const [form] = Form.useForm<DecisionValues>()
  const outcome = Form.useWatch('outcome', form) ?? 'APPROVED'
  // Подписываемся на варианты, чтобы подсказка с лимитами менялась вместе с продуктом
  const watchedOffers = Form.useWatch('offers', form) as OfferDraft[] | undefined
  const products = useListProducts()
  const productByCode = new Map((products.data ?? []).map((p) => [p.code, p]))

  const decide = useDossierCommand(application.id, (values: DecisionValues) => {
    const offers = values.outcome === 'REJECTED' ? [] : (values.offers ?? [])
    return decideManually(
      application.id,
      {
        version: application.version,
        outcome: values.outcome,
        comment: values.comment.trim(),
        reason_codes: values.reason_codes ?? [],
        offers: values.outcome === 'APPROVED' ? offers.slice(0, 1) : offers,
      },
      idempotent(),
    )
  })

  const submit = (values: DecisionValues) =>
    decide.mutate(values, {
      onSuccess: () => notifySuccess('Решение сохранено, клиент уже видит его в кабинете'),
      onError: (error) => {
        if (error.isValidation) form.setFields(error.fieldErrors as never)
      },
    })

  return (
    <Form<DecisionValues>
      form={form}
      layout="vertical"
      requiredMark={false}
      initialValues={{ outcome: 'APPROVED', offers: initialOffers(dossier), reason_codes: [] }}
      onFinish={submit}
    >
      <Form.Item name="outcome" label="Решение">
        <OutcomeSwitch />
      </Form.Item>

      {outcome !== 'REJECTED' && (
        <Form.List name="offers">
          {(fields, { add, remove }) => {
            const limit = outcome === 'APPROVED' ? 1 : 3
            return (
              <Space direction="vertical" style={{ width: '100%', marginBottom: 16 }} size="small">
                <Typography.Text type="secondary">
                  {outcome === 'APPROVED' ? 'Условия' : 'Варианты для клиента, до трёх'} · ставку и платёж сервер посчитает по политике
                </Typography.Text>
                {fields.slice(0, limit).map((field, index) => {
                  const code = watchedOffers?.[field.name]?.product_code as ProductCode | undefined
                  const product = code ? productByCode.get(code) : undefined
                  return (
                    <div key={field.key} className="offer-draft" data-testid={`decision-offer-${index}`}>
                      <div className="offer-draft-row">
                        {outcome === 'COUNTER_OFFER' && (
                          <Form.Item name={[field.name, 'kind']} style={{ flex: 1, minWidth: 150 }} rules={[{ required: true }]}>
                            <Select options={KINDS.map((k) => ({ value: k, label: t(`alternatives.${k}.title`) }))} />
                          </Form.Item>
                        )}
                        <Form.Item name={[field.name, 'product_code']} style={{ flex: 1, minWidth: 150 }} rules={[{ required: true }]}>
                          <Select
                            loading={products.isPending}
                            options={
                              products.data
                                ? products.data.map((p) => ({ value: p.code, label: p.name }))
                                : code && [{ value: code, label: t(`product.${code}.name`) }]
                            }
                          />
                        </Form.Item>
                        {fields.length > 1 && (
                          <Button type="text" icon={<DeleteOutlined />} onClick={() => remove(field.name)} aria-label="Убрать вариант" />
                        )}
                      </div>
                      <div className="offer-draft-row">
                        <Form.Item
                          name={[field.name, 'amount_rub']}
                          label="Сумма, ₽"
                          style={{ flex: 3 }}
                          rules={[{ required: true, message: t('errors.REQUIRED') }]}
                          extra={product && `${formatRub(product.min_amount_rub)} — ${formatRub(product.max_amount_rub)}`}
                        >
                          <InputNumber<number>
                            min={1}
                            step={100_000}
                            style={{ width: '100%' }}
                            formatter={(v) => (v ? String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') : '')}
                            parser={(v) => Number((v ?? '').replace(/\D/g, ''))}
                            data-testid={`decision-offer-${index}-amount`}
                          />
                        </Form.Item>
                        <Form.Item
                          name={[field.name, 'term_months']}
                          label="Срок, мес."
                          style={{ flex: 2 }}
                          rules={[{ required: true, message: t('errors.REQUIRED') }]}
                          extra={product && `${formatMonths(product.min_term_months)} — ${formatMonths(product.max_term_months)}`}
                        >
                          <InputNumber min={1} style={{ width: '100%' }} data-testid={`decision-offer-${index}-term`} />
                        </Form.Item>
                      </div>
                      {outcome === 'COUNTER_OFFER' && (
                        <Form.Item name={[field.name, 'umbrella_guarantee']} valuePropName="checked" style={{ marginBottom: 0 }}>
                          <Checkbox>{t('alternatives.UMBRELLA_MSP.title')}</Checkbox>
                        </Form.Item>
                      )}
                    </div>
                  )
                })}
                {outcome === 'COUNTER_OFFER' && fields.length < limit && (
                  <Button
                    icon={<PlusOutlined />}
                    onClick={() => add({ ...(form.getFieldValue(['offers', 0]) as OfferDraft), kind: 'SMALLER_AMOUNT' })}
                    block
                  >
                    Добавить вариант
                  </Button>
                )}
              </Space>
            )
          }}
        </Form.List>
      )}

      {outcome !== 'APPROVED' && (
        <Form.Item name="reason_codes" label="Причины для клиента">
          <Select
            mode="multiple"
            allowClear
            placeholder="Клиент увидит их простым языком с советом"
            options={REASON_CODES.map((code) => ({ value: code, label: reasonText(code) }))}
            optionFilterProp="label"
            data-testid="decision-reasons"
          />
        </Form.Item>
      )}

      <Form.Item
        name="comment"
        label="Комментарий"
        rules={[{ required: true, whitespace: true, message: 'Объясните решение — комментарий попадёт в историю заявки' }]}
      >
        <Input.TextArea rows={3} maxLength={1000} placeholder="Например: залог покрывает сумму" data-testid="decision-comment" />
      </Form.Item>

      <Button
        type="primary"
        htmlType="submit"
        block
        size="large"
        danger={outcome === 'REJECTED'}
        loading={decide.isPending}
        data-testid="decision-submit"
      >
        {outcome === 'REJECTED' ? 'Отказать' : outcome === 'COUNTER_OFFER' ? 'Предложить варианты' : 'Одобрить'}
      </Button>
    </Form>
  )
}

type InfoValues = { what: string; comment: string; due_in_days: number }

function InfoRequestModal({ dossier, open, onClose }: { dossier: Dossier; open: boolean; onClose: () => void }) {
  const { application } = dossier
  const [form] = Form.useForm<InfoValues>()
  const request = useDossierCommand(application.id, (values: InfoValues) => {
    const body: InfoRequestCreate = {
      what: values.what,
      kind: 'DOCUMENT',
      comment: values.comment.trim(),
      due_in_days: values.due_in_days,
    }
    return createInfoRequest(application.id, { version: application.version, ...body }, idempotent())
  })

  return (
    <Modal
      open={open}
      title="Запросить у клиента"
      okText="Отправить запрос"
      cancelText="Отмена"
      confirmLoading={request.isPending}
      onCancel={onClose}
      onOk={() => form.submit()}
      okButtonProps={{ 'data-testid': 'info-request-submit' } as never}
      destroyOnHidden
    >
      <Form<InfoValues>
        form={form}
        layout="vertical"
        requiredMark={false}
        initialValues={{ what: WHAT_CODES[0], due_in_days: 3 }}
        onFinish={(values) =>
          request.mutate(values, {
            onSuccess: () => {
              notifySuccess('Запрос отправлен клиенту')
              onClose()
            },
            onError: (error) => {
              if (error.isValidation) form.setFields(error.fieldErrors as never)
            },
          })
        }
      >
        <Form.Item name="what" label="Что нужно">
          <Select
            options={[
              ...WHAT_CODES.map((code) => ({ value: code, label: t(`info_request.what.${code}`) })),
              { value: 'OTHER', label: 'Другое — опишу в комментарии' },
            ]}
            data-testid="info-request-what"
          />
        </Form.Item>
        <Form.Item
          name="comment"
          label="Комментарий для клиента"
          rules={[{ required: true, whitespace: true, message: 'Напишите, что именно нужно и зачем' }]}
        >
          <Input.TextArea rows={3} maxLength={500} placeholder="Например: ПТС на тягачи из описи залога" data-testid="info-request-comment" />
        </Form.Item>
        <Form.Item name="due_in_days" label="Срок ответа, дней">
          <InputNumber min={1} max={30} />
        </Form.Item>
      </Form>
    </Modal>
  )
}

/** Что сотрудник может сделать сейчас. Набор кнопок решает сервер через available_actions */
export function ActionsCard({ dossier }: { dossier: Dossier }) {
  const { application } = dossier
  const actions = new Set(dossier.available_actions ?? [])
  const [infoOpen, setInfoOpen] = useState(false)

  const assign = useDossierCommand(application.id, () =>
    assignApplication(application.id, { version: application.version }, idempotent()),
  )
  const release = useDossierCommand(application.id, () =>
    releaseApplication(application.id, { version: application.version }, idempotent()),
  )

  const hint =
    application.status !== 'MANUAL_REVIEW'
      ? 'Заявка не на ручной проверке — решение андеррайтера не требуется'
      : dossier.assignee
        ? `Заявку ведёт ${dossier.assignee.name ?? t('actor.UNDERWRITER')}`
        : 'Возьмите заявку в работу, чтобы принять решение'

  return (
    <Card title="Решение" className="actions-card" data-testid="dossier-actions">
      {actions.size === 0 && <Alert type="info" showIcon message={hint} />}

      {actions.has('ASSIGN') && (
        <Space direction="vertical" style={{ width: '100%' }}>
          <Typography.Text type="secondary">{hint}</Typography.Text>
          <Button type="primary" size="large" block loading={assign.isPending} onClick={() => assign.mutate(undefined)} data-testid="dossier-assign">
            Взять в работу
          </Button>
        </Space>
      )}

      {actions.has('DECIDE') && <DecisionForm dossier={dossier} />}

      {(actions.has('REQUEST_INFO') || actions.has('RELEASE')) && (
        <div className="actions-secondary">
          {actions.has('REQUEST_INFO') && (
            <Button block onClick={() => setInfoOpen(true)} data-testid="dossier-request-info">
              Запросить документы
            </Button>
          )}
          {actions.has('RELEASE') && (
            <Button type="text" block loading={release.isPending} onClick={() => release.mutate(undefined)} data-testid="dossier-release">
              Вернуть в очередь
            </Button>
          )}
        </div>
      )}

      <InfoRequestModal dossier={dossier} open={infoOpen} onClose={() => setInfoOpen(false)} />
    </Card>
  )
}
