/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type InfoRequestStatus = typeof InfoRequestStatus[keyof typeof InfoRequestStatus];


export const InfoRequestStatus = {
  OPEN: 'OPEN',
  ANSWERED: 'ANSWERED',
  EXPIRED: 'EXPIRED',
} as const;
