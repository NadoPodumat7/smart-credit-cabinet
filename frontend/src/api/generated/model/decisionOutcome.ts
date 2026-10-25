/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type DecisionOutcome = typeof DecisionOutcome[keyof typeof DecisionOutcome];


export const DecisionOutcome = {
  APPROVED: 'APPROVED',
  COUNTER_OFFER: 'COUNTER_OFFER',
  REJECTED: 'REJECTED',
  INFO_REQUESTED: 'INFO_REQUESTED',
  MANUAL_REVIEW: 'MANUAL_REVIEW',
} as const;
