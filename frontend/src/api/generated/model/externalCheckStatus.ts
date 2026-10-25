/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type ExternalCheckStatus = typeof ExternalCheckStatus[keyof typeof ExternalCheckStatus];


export const ExternalCheckStatus = {
  OK: 'OK',
  PENDING: 'PENDING',
  ERROR: 'ERROR',
  SKIPPED: 'SKIPPED',
} as const;
