/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { AlternativeKind } from './alternativeKind';
import type { OfferStatus } from './offerStatus';
import type { ProductCode } from './productCode';
import type { ScheduleItem } from './scheduleItem';

export interface Offer {
  id: string;
  kind: AlternativeKind;
  product_code: ProductCode;
  amount_rub: number;
  term_months: number;
  rate_pct: number;
  monthly_payment_rub: number;
  overpayment_rub: number;
  umbrella_guarantee?: boolean;
  expires_at: string;
  /** Та же строка графика, что в калькуляторе и договоре */
  schedule?: ScheduleItem[];
  /** Принять можно только ACTIVE */
  status?: OfferStatus;
}
