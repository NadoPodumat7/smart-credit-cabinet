/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type DisbursementStatus = typeof DisbursementStatus[keyof typeof DisbursementStatus];


export const DisbursementStatus = {
  PENDING: 'PENDING',
  FAILED: 'FAILED',
  DONE: 'DONE',
} as const;
