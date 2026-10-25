/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ScheduleItem } from './scheduleItem';

export interface Calculation {
  amount_rub: number;
  term_months: number;
  rate_pct: number;
  monthly_payment_rub: number;
  overpayment_rub: number;
  total_rub: number;
  schedule?: ScheduleItem[];
}
