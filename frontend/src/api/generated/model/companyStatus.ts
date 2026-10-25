/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type CompanyStatus = typeof CompanyStatus[keyof typeof CompanyStatus];


export const CompanyStatus = {
  ACTIVE: 'ACTIVE',
  LIQUIDATING: 'LIQUIDATING',
  LIQUIDATED: 'LIQUIDATED',
  BANKRUPT: 'BANKRUPT',
} as const;
