/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export interface Consent {
  given: boolean;
  /** Ставит сервер при переходе given false → true */
  readonly given_at?: string;
}
