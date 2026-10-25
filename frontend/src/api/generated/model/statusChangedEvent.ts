/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationStatus } from './applicationStatus';

/**
 * Событие outbox `application.status_changed` (docs/events.md)
 */
export interface StatusChangedEvent {
  application_id: string;
  from: ApplicationStatus;
  to: ApplicationStatus;
  /** @nullable */
  reason?: string | null;
  correlation_id: string;
  occurred_at: string;
}
