/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Принять можно только ACTIVE
 */
export type OfferStatus = typeof OfferStatus[keyof typeof OfferStatus];


export const OfferStatus = {
  ACTIVE: 'ACTIVE',
  ACCEPTED: 'ACCEPTED',
  DECLINED: 'DECLINED',
  EXPIRED: 'EXPIRED',
} as const;
