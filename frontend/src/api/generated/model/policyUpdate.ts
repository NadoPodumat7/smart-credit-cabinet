/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { PolicyUpdateParams } from './policyUpdateParams';

export interface PolicyUpdate {
  /**
     * Только изменяемые параметры PolicyParams, вложенные объекты сливаются:
     * `{"grade_premium_pp": {"C": 4}}` меняет только рейтинг C. Остальное — из активной версии.
     */
  params: PolicyUpdateParams;
  /** @minLength 1 */
  comment: string;
}
