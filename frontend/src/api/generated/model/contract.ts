/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ContractStatus } from './contractStatus';
import type { Disbursement } from './disbursement';
import type { Offer } from './offer';
import type { ScheduleItem } from './scheduleItem';

export interface Contract {
  id: string;
  number: string;
  status: ContractStatus;
  offer: Offer;
  schedule?: ScheduleItem[];
  /** @nullable */
  signed_at?: string | null;
  disbursement?: Disbursement | null;
}
