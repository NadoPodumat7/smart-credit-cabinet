/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Me } from './me';
import type { TokenTokenType } from './tokenTokenType';

export interface Token {
  access_token: string;
  token_type: TokenTokenType;
  /** Секунды */
  expires_in: number;
  me: Me;
}
