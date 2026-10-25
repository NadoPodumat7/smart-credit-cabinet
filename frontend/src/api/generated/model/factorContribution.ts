/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ReasonCode } from './reasonCode';

export interface FactorContribution {
  factor: string;
  /** Значение признака */
  value?: unknown;
  points: number;
  max_points?: number;
  reason_code?: ReasonCode | null;
}
