/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { CollateralType } from './collateralType';

export interface Collateral {
  type: CollateralType;
  /** @minimum 0 */
  value_rub: number;
  description?: string;
}
