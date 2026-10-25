/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export interface CalculationRequest {
  /** @minimum 1 */
  amount_rub: number;
  /** @minimum 1 */
  term_months: number;
  /** Если не задана — базовая ставка продукта */
  rate_pct?: number;
}
