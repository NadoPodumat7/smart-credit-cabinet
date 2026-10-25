import { Card, Result, Space, Tag, Typography } from 'antd'
import { useParams } from 'react-router-dom'
import { useLiveApplication } from '@/api/applicationEvents'
import { t } from '@/copy'
import { statusTexts } from '@/copy/status'
import { PagePlaceholder } from '@/shared/ui/PagePlaceholder'

// Заглушки экранов кабинета клиента. Каждый экран переедет в свой файл по мере готовности.

export function WizardPage() {
  return (
    <PagePlaceholder
      title="Что нужно вашему бизнесу?"
      description="3–4 простых вопроса: задача, сумма, срок, есть ли залог. В конце — подходящий продукт и объяснение, почему именно он."
      eta="чт вечер"
    />
  )
}

export function ProductsPage() {
  return (
    <PagePlaceholder
      title="Кредитные продукты"
      description="Экспресс-кредит, овердрафт, кредитная линия и кредит на развитие с калькулятором платежа."
      eta="чт вечер"
    />
  )
}

export function ApplicationsPage() {
  return (
    <PagePlaceholder
      title="Мои заявки"
      description="Все заявки организации: черновики, на рассмотрении и завершённые."
      eta="пт"
    />
  )
}

export function ApplicationFormPage() {
  const { id } = useParams()
  return (
    <PagePlaceholder
      title={id ? 'Продолжить заявку' : 'Новая заявка'}
      description="Анкета по шагам: ИНН заполнит данные из ЕГРЮЛ, черновик сохраняется автоматически, у каждого поля есть подсказка."
      eta="пт до 13:00"
    />
  )
}

export function ApplicationPage() {
  const { id = '' } = useParams()
  const { query, live } = useLiveApplication(id)
  const application = query.data

  if (query.isPending) return <Card loading />
  if (!application) return <Result status="404" title={t('errors.NOT_FOUND')} />

  const texts = statusTexts(application.status, application.status_context)
  const decision = application.decision

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card>
        <Space align="center" style={{ justifyContent: 'space-between', width: '100%' }}>
          <Typography.Title level={2} style={{ margin: 0 }} data-testid="application-status">
            {texts.title}
          </Typography.Title>
          {/* Без SSE статус всё равно обновится опросом, просто медленнее */}
          <Tag color={live ? 'success' : 'default'}>{live ? 'Обновляется сама' : 'Обновление раз в 10 с'}</Tag>
        </Space>
        <Typography.Paragraph style={{ marginTop: 16, fontSize: 16 }}>{texts.now}</Typography.Paragraph>
        {texts.next && <Typography.Paragraph>{texts.next}</Typography.Paragraph>}
        {texts.when && <Typography.Paragraph type="secondary">{texts.when}</Typography.Paragraph>}
      </Card>

      {decision && (
        <Card title="Почему такое решение">
          {decision.explanation ? (
            <Typography.Paragraph data-testid="decision-explanation">{decision.explanation}</Typography.Paragraph>
          ) : (
            <Space direction="vertical">
              {decision.reason_codes.map((code) => (
                <Typography.Paragraph key={code} style={{ margin: 0 }}>
                  {t(`reason_codes.${code}.client`)}
                </Typography.Paragraph>
              ))}
            </Space>
          )}
        </Card>
      )}

      <PagePlaceholder
        title="Действия по заявке"
        description="Оферта, дозапрос, подписание и история — по available_actions заявки."
        eta="пт–сб"
      />
    </Space>
  )
}
