/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type DocumentKind = typeof DocumentKind[keyof typeof DocumentKind];


export const DocumentKind = {
  BANK_STATEMENT: 'BANK_STATEMENT',
  FINANCIAL_REPORT: 'FINANCIAL_REPORT',
  COLLATERAL_DOC: 'COLLATERAL_DOC',
  OTHER: 'OTHER',
} as const;
