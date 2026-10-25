/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { ClientDecision } from './clientDecision';
import type { DecisionDecidedBy } from './decisionDecidedBy';
import type { ReasonCode } from './reasonCode';

export type Decision = ClientDecision & ({
  id: string;
  decided_by: DecisionDecidedBy;
  author?: Actor;
  /** @nullable */
  comment?: string | null;
  policy_version: string;
  stop_factors?: ReasonCode[];
});
