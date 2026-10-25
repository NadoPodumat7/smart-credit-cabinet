/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export interface VersionedCommand {
  /**
     * Версия заявки, которую видел клиент; устаревшая → 409 VERSION_CONFLICT
     * @minimum 1
     */
  version: number;
}
