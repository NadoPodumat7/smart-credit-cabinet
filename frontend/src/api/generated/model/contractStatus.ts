/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type ContractStatus = typeof ContractStatus[keyof typeof ContractStatus];


export const ContractStatus = {
  DRAFT: 'DRAFT',
  READY_TO_SIGN: 'READY_TO_SIGN',
  SIGNED: 'SIGNED',
} as const;
