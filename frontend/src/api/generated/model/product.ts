/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ProductCode } from './productCode';

export interface Product {
  code: ProductCode;
  name: string;
  description?: string;
  min_amount_rub: number;
  max_amount_rub: number;
  min_term_months: number;
  max_term_months: number;
  min_business_age_months: number;
  collateral_required?: boolean;
  /** Индикативная ставка «от» для витрины и калькулятора */
  base_rate_pct?: number;
}
