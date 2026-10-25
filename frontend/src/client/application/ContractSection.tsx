import { Alert, Button, Card, Collapse, Descriptions, Input, Space, Typography } from 'antd'
import { useState } from 'react'
import { describeError } from '@/api/errors'
import { idempotent, useApplicationCommand } from '@/api/applicationCommands'
import {
  getGetContractQueryKey,
  signContract,
  useGetContract,
  useIssueSigningCode,
} from '@/api/generated/endpoints/contract/contract'
import type { Application, ApplicationStatus } from '@/api/generated/model'
import { t } from '@/copy'
import { formatDate, formatDateTime, formatMonths, formatPercent, formatRub } from '@/shared/format'
import { ScheduleTable } from '@/shared/ui/ScheduleTable'

// Договор есть с момента формирования и до выдачи
const CONTRACT_STATUSES = new Set<ApplicationStatus>(['SIGNING', 'SIGNED', 'DISBURSING', 'DISBURSEMENT_FAILED', 'DISBURSED'])

/** Подписание кодом: код показывается на экране вместо SMS (ТЗ запрещает SMS в сценарии) */
function SigningForm({ application }: { application: Application }) {
  const [code, setCode] = useState('')
  const issue = useIssueSigningCode({ mutation: { meta: { silent: true } } })
  // Ошибку кода показываем под полем, а не всплывающим уведомлением
  const sign = useApplicationCommand(
    application.id,
    (value: string) => signContract(application.id, { version: application.version, code: value }, idempotent()),
    { silent: true },
  )
  const error = issue.error ?? sign.error

  return (
    <Space direction="vertical" size="middle" style={{ width: '100%' }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        {t('signing.title')}
      </Typography.Title>
      {issue.data ? (
        <>
          <Alert
            type="info"
            showIcon
            message={t('signing.code_hint', { code: issue.data.code })}
            data-testid="signing-code"
          />
          <Input.OTP
            length={6}
            value={code}
            onChange={setCode}
            formatter={(value) => value.replace(/\D/g, '')}
            size="large"
            data-testid="signing-input"
          />
          <Space wrap>
            <Button
              type="primary"
              size="large"
              disabled={code.length !== 6}
              loading={sign.isPending}
              onClick={() => sign.mutate(code)}
              data-testid="signing-submit"
            >
              {t('signing.button')}
            </Button>
            <Button
              size="large"
              loading={issue.isPending}
              onClick={() => {
                setCode('')
                sign.reset()
                issue.mutate({ id: application.id })
              }}
            >
              Получить новый код
            </Button>
          </Space>
        </>
      ) : (
        <Button
          type="primary"
          size="large"
          loading={issue.isPending}
          onClick={() => issue.mutate({ id: application.id })}
          data-testid="signing-get-code"
        >
          Получить код для подписания
        </Button>
      )}
      {error && <Typography.Text type="danger">{describeError(error).title}</Typography.Text>}
    </Space>
  )
}

/** Договор: условия, график, подписание и статус выдачи */
export function ContractSection({ application }: { application: Application }) {
  const visible = CONTRACT_STATUSES.has(application.status)
  // Ключ со статусом: на каждом шаге выдачи договор перечитывается вместе с заявкой
  const { data: contract } = useGetContract(application.id, {
    query: {
      enabled: visible,
      queryKey: [...getGetContractQueryKey(application.id), application.status],
      meta: { silent: true },
    },
  })

  if (!visible || !contract) return null
  const { offer, disbursement } = contract
  const schedule = contract.schedule ?? offer.schedule ?? []
  const canSign = application.available_actions?.includes('SIGN') ?? false

  return (
    <Card className="hud" title={`Договор № ${contract.number}`} data-testid="contract">
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <Descriptions column={{ xs: 1, md: 3 }} size="small">
          <Descriptions.Item label="Сумма">{formatRub(offer.amount_rub)}</Descriptions.Item>
          <Descriptions.Item label="Срок">{formatMonths(offer.term_months)}</Descriptions.Item>
          <Descriptions.Item label={t('result.rate')}>{formatPercent(offer.rate_pct)}</Descriptions.Item>
          <Descriptions.Item label={t('result.monthly_payment')}>{formatRub(offer.monthly_payment_rub)}</Descriptions.Item>
          <Descriptions.Item label={t('result.overpayment')}>{formatRub(offer.overpayment_rub)}</Descriptions.Item>
          {contract.signed_at && (
            <Descriptions.Item label="Подписан">{formatDateTime(contract.signed_at)}</Descriptions.Item>
          )}
        </Descriptions>

        {disbursement?.status === 'DONE' && (
          <Alert
            type="success"
            showIcon
            message={`${formatRub(disbursement.amount_rub ?? offer.amount_rub)} перечислены${disbursement.account_mask ? ` на счёт ${disbursement.account_mask}` : ''}`}
            description={disbursement.disbursed_at ? formatDate(disbursement.disbursed_at) : undefined}
          />
        )}

        {canSign && <SigningForm application={application} />}

        {schedule.length > 0 && (
          // После выдачи график — главное на экране, до неё — справка под условиями
          <Collapse
            defaultActiveKey={application.status === 'DISBURSED' ? ['schedule'] : []}
            items={[{ key: 'schedule', label: t('result.schedule'), children: <ScheduleTable schedule={schedule} /> }]}
          />
        )}
      </Space>
    </Card>
  )
}
