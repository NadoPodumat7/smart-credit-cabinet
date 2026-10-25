/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { InfoRequestCreate } from './infoRequestCreate';
import type { ManualDecisionRequestOutcome } from './manualDecisionRequestOutcome';
import type { OfferDraft } from './offerDraft';
import type { ReasonCode } from './reasonCode';
import type { VersionedCommand } from './versionedCommand';

export type ManualDecisionRequest = VersionedCommand & {
  outcome: ManualDecisionRequestOutcome;
  /** @minLength 1 */
  comment: string;
  reason_codes?: ReasonCode[];
  /** Для APPROVED (одно) и COUNTER_OFFER (2–3); ставку и платёж сервер пересчитывает сам */
  offers?: OfferDraft[];
  info_request?: InfoRequestCreate;
};
