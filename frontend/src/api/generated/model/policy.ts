/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { PolicyParams } from './policyParams';

export interface Policy {
  version: string;
  params: PolicyParams;
  comment: string;
  created_at: string;
  created_by?: Actor | null;
}
