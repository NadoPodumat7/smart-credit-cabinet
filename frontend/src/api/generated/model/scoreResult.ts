/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { FactorContribution } from './factorContribution';
import type { ReasonCode } from './reasonCode';
import type { ScoreResultGrade } from './scoreResultGrade';

/**
 * Выход risk.score(); финальные поля согласуются с risk/api.py
 */
export interface ScoreResult {
  score: number;
  grade: ScoreResultGrade;
  /**
     * @minimum 0
     * @maximum 1
     */
  pd: number;
  model_version: string;
  factors?: FactorContribution[];
  reason_codes?: ReasonCode[];
  /** true, если скоринг не выполнялся из-за стоп-фактора */
  skipped?: boolean;
  /** Вторая модель (scorecard v2) на тех же признаках — для сравнения, на решение не влияет */
  challenger?: ScoreResult | null;
}
