/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { ApplicationSummary } from './applicationSummary';
import type { QueueItemGrade } from './queueItemGrade';
import type { ReasonCode } from './reasonCode';
import type { SlaState } from './slaState';

export type QueueItem = ApplicationSummary & ({
  organization_name: string;
  organization_inn_masked?: string;
  /** @nullable */
  grade?: QueueItemGrade;
  manual_reason_codes?: ReasonCode[];
  assignee?: Actor | null;
  sla: SlaState;
  sla_due_at?: string;
});
