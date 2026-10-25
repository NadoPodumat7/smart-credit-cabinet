/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { DecisionOutcome } from './decisionOutcome';
import type { Offer } from './offer';
import type { ReasonCode } from './reasonCode';

/**
 * Решение без внутренних деталей скоринга
 */
export interface ClientDecision {
  outcome: DecisionOutcome;
  reason_codes: ReasonCode[];
  offers?: Offer[];
  /**
     * Текст LLM (профиль ai). Появляется через несколько секунд после решения, статус при этом
     * не меняется — фронт перечитывает заявку; null — LLM выключена или ещё не ответила, текст из шаблонов ru.json
     * @nullable
     */
  explanation?: string | null;
  decided_at: string;
}
