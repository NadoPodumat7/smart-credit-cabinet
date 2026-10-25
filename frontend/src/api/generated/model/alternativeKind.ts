/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * REQUESTED — условия как в заявке; остальные — copy/ru.json → alternatives
 */
export type AlternativeKind = typeof AlternativeKind[keyof typeof AlternativeKind];


export const AlternativeKind = {
  REQUESTED: 'REQUESTED',
  SMALLER_AMOUNT: 'SMALLER_AMOUNT',
  LONGER_TERM: 'LONGER_TERM',
  OTHER_PRODUCT: 'OTHER_PRODUCT',
  UMBRELLA_MSP: 'UMBRELLA_MSP',
} as const;
