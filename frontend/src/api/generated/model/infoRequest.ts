/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { InfoRequestKind } from './infoRequestKind';
import type { InfoRequestStatus } from './infoRequestStatus';

export interface InfoRequest {
  id: string;
  what: string;
  kind: InfoRequestKind;
  /** @nullable */
  comment?: string | null;
  status: InfoRequestStatus;
  created_by: Actor;
  created_at: string;
  due_at: string;
  /** @nullable */
  answer_text?: string | null;
  document_ids?: string[];
  /** @nullable */
  answered_at?: string | null;
}
