/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { AlternativeKind } from './alternativeKind';
import type { ProductCode } from './productCode';

export interface OfferDraft {
  kind: AlternativeKind;
  product_code: ProductCode;
  /** @minimum 1 */
  amount_rub: number;
  /** @minimum 1 */
  term_months: number;
  umbrella_guarantee?: boolean;
}
