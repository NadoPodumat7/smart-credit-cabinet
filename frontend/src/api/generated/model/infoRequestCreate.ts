/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { InfoRequestKind } from './infoRequestKind';

export interface InfoRequestCreate {
  /** Код того, что нужно; текст — ru.json или comment */
  what: string;
  kind: InfoRequestKind;
  /** @minLength 1 */
  comment: string;
  /**
     * @minimum 1
     * @maximum 30
     */
  due_in_days?: number;
}
