/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { PolicyParamsUmbrellaGradesItem } from './policyParamsUmbrellaGradesItem';

/**
 * Зонтичное поручительство Корпорации МСП
 */
export type PolicyParamsUmbrella = {
  /** Доля кредита под поручительством */
  share?: number;
  excluded_okved_prefixes?: string[];
  grades?: PolicyParamsUmbrellaGradesItem[];
};
