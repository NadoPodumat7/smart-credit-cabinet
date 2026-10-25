/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationFormConsents } from './applicationFormConsents';
import type { Collateral } from './collateral';
import type { Goal } from './goal';
import type { ProductCode } from './productCode';

/**
 * Поля анкеты. В черновике все необязательны, полноту проверяет подача.
 */
export interface ApplicationForm {
  product_code?: ProductCode;
  /** @minimum 1 */
  amount_rub?: number;
  /** @minimum 1 */
  term_months?: number;
  /** @maxLength 500 */
  purpose?: string;
  goal?: Goal;
  /** @minimum 0 */
  declared_monthly_revenue_rub?: number;
  /** @minimum 0 */
  current_loans_payment_rub?: number;
  collateral?: Collateral | null;
  consents?: ApplicationFormConsents;
}
