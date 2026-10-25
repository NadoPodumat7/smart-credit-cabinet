/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type ManualDecisionRequestOutcome = typeof ManualDecisionRequestOutcome[keyof typeof ManualDecisionRequestOutcome];


export const ManualDecisionRequestOutcome = {
  APPROVED: 'APPROVED',
  COUNTER_OFFER: 'COUNTER_OFFER',
  REJECTED: 'REJECTED',
  INFO_REQUESTED: 'INFO_REQUESTED',
} as const;
