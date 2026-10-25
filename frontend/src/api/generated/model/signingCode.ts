/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export interface SigningCode {
  /**
     * Демо — показывается на экране вместо SMS
     * @pattern ^\d{6}$
     */
  code: string;
  expires_at: string;
}
