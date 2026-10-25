/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { DisbursementStatus } from './disbursementStatus';

export interface Disbursement {
  status: DisbursementStatus;
  attempts: number;
  /**
     * Номер кредита в АБС
     * @nullable
     */
  loan_id?: string | null;
  amount_rub?: number;
  account_mask?: string;
  /** @nullable */
  disbursed_at?: string | null;
}
