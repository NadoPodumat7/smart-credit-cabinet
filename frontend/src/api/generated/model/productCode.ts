/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Название и описание — в copy/ru.json → product.{code}
 */
export type ProductCode = typeof ProductCode[keyof typeof ProductCode];


export const ProductCode = {
  EXPRESS: 'EXPRESS',
  OVERDRAFT: 'OVERDRAFT',
  CREDIT_LINE: 'CREDIT_LINE',
  DEVELOPMENT: 'DEVELOPMENT',
} as const;
