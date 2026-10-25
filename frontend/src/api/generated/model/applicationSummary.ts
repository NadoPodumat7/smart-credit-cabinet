/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationStatus } from './applicationStatus';
import type { ProductCode } from './productCode';

export interface ApplicationSummary {
  id: string;
  number: string;
  status: ApplicationStatus;
  version: number;
  product_code?: ProductCode;
  amount_rub?: number;
  term_months?: number;
  created_at: string;
  updated_at: string;
}
