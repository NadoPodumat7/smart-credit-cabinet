/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { ApplicationStatus } from './applicationStatus';

export interface StatusTransition {
  /** Порядковый id записи истории; он же id события SSE */
  id: number;
  from: ApplicationStatus | null;
  to: ApplicationStatus;
  actor: Actor;
  /**
     * Reason code или комментарий
     * @nullable
     */
  reason?: string | null;
  /**
     * Комментарий андеррайтера к решению
     * @nullable
     */
  comment?: string | null;
  correlation_id?: string;
  occurred_at: string;
}
