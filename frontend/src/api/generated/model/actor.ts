/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ActorType } from './actorType';

export interface Actor {
  type: ActorType;
  /** @nullable */
  user_id?: string | null;
  /**
     * ФИО; для SYSTEM — имя шага конвейера
     * @nullable
     */
  name?: string | null;
}
