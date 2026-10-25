import type { ApplicationStatus, InfoRequest, StatusContext } from '@/api/generated/model'
import { formatDate as date, formatNumber } from '@/shared/format'
import { hasCopy, t } from './index'

/** status_context заявки → значения плейсхолдеров copy/ru.json → status.{STATUS} */
function statusParams(context: StatusContext | undefined): Record<string, string | number> {
  if (!context) return {}
  const params: Record<string, string | number> = {}
  if (context.what?.length) {
    // Нет текста для кода — показываем код: пропуск виден, а не прячется
    params.what = context.what
      .map((code) => (hasCopy(`info_request.what.${code}`) ? t(`info_request.what.${code}`) : code))
      .join(', ')
  }
  if (context.due_date) params.due_date = date(context.due_date)
  if (context.expires_at) params.expires_at = date(context.expires_at)
  if (context.first_payment_date) params.first_payment_date = date(context.first_payment_date)
  if (context.source) params.source = t(`sources.${context.source}.name`)
  if (context.amount !== undefined) params.amount = formatNumber(context.amount)
  if (context.account_mask) params.account_mask = context.account_mask
  if (context.retry_days !== undefined) params.retry_days = context.retry_days
  return params
}

/** Тексты «что сейчас — что дальше — когда» для статуса заявки */
export function statusTexts(status: ApplicationStatus, context?: StatusContext) {
  const params = statusParams(context)
  const text = (part: string) => t(`status.${status}.${part}`, params)
  return { title: text('title'), now: text('now'), next: text('next'), when: text('when') }
}

/** Что просит банк: текст по коду из ru.json, иначе комментарий андеррайтера */
export function infoRequestText(request: InfoRequest) {
  if (hasCopy(`info_request.what.${request.what}`)) return t(`info_request.what.${request.what}`)
  return request.comment ?? request.what
}
