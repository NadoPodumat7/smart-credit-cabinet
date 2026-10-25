import { Tag } from 'antd'
import type { ApplicationStatus } from '@/api/generated/model'
import { t } from '@/copy'

// Цвет по смыслу для клиента: ждём его действий, всё хорошо, отказ, закрыта, идёт работа
const TONE: Partial<Record<ApplicationStatus, string>> = {
  DRAFT: 'default',
  INFO_REQUESTED: 'warning',
  ENRICHMENT_PENDING: 'warning',
  DISBURSEMENT_FAILED: 'warning',
  APPROVED: 'success',
  COUNTER_OFFER: 'warning',
  SIGNING: 'warning',
  SIGNED: 'success',
  DISBURSED: 'success',
  REJECTED: 'error',
  CANCELLED: 'default',
  EXPIRED: 'default',
  OFFER_DECLINED: 'default',
}

/** Статус заявки: текст из copy/ru.json → status (клиенту) или status_bank (сотруднику) */
export function StatusTag({ status, bank = false }: { status: ApplicationStatus; bank?: boolean }) {
  const title = bank ? t(`status_bank.${status}`) : t(`status.${status}.title`)
  return <Tag color={TONE[status] ?? 'processing'}>{title}</Tag>
}
