/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Таблица переходов — docs/state-machine.md (генерируется из кода). Тексты — copy/ru.json → status.
 */
export type ApplicationStatus = typeof ApplicationStatus[keyof typeof ApplicationStatus];


export const ApplicationStatus = {
  DRAFT: 'DRAFT',
  SUBMITTED: 'SUBMITTED',
  VALIDATING: 'VALIDATING',
  INFO_REQUESTED: 'INFO_REQUESTED',
  ENRICHING: 'ENRICHING',
  ENRICHMENT_PENDING: 'ENRICHMENT_PENDING',
  SCORING: 'SCORING',
  DECISION: 'DECISION',
  MANUAL_REVIEW: 'MANUAL_REVIEW',
  APPROVED: 'APPROVED',
  COUNTER_OFFER: 'COUNTER_OFFER',
  OFFER_ACCEPTED: 'OFFER_ACCEPTED',
  SIGNING: 'SIGNING',
  SIGNED: 'SIGNED',
  DISBURSING: 'DISBURSING',
  DISBURSEMENT_FAILED: 'DISBURSEMENT_FAILED',
  DISBURSED: 'DISBURSED',
  REJECTED: 'REJECTED',
  CANCELLED: 'CANCELLED',
  EXPIRED: 'EXPIRED',
  OFFER_DECLINED: 'OFFER_DECLINED',
} as const;
