/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { GradeMap } from './gradeMap';
import type { PolicyParamsGradeLimitMultiplier } from './policyParamsGradeLimitMultiplier';
import type { PolicyParamsUmbrella } from './policyParamsUmbrella';

/**
 * Параметры кредитной политики Risk & AI (risk/policy.py, POLICY_V1). Скоринговая модель
 * (баллы, рейтинги) — не политика: её версия в ScoreResult.model_version.
 */
export interface PolicyParams {
  /** Ключевая ставка ЦБ, % */
  key_rate_pct?: number;
  /** Надбавка к ставке за рейтинг, п. п. */
  grade_premium_pp?: GradeMap;
  /** Множитель лимита по рейтингу (E — 0, отказ) */
  grade_limit_multiplier?: PolicyParamsGradeLimitMultiplier;
  /** Все платежи по кредитам не больше этой доли оборота */
  max_debt_load?: number;
  /** Скидка к ставке, если залог покрывает сумму, п. п. */
  collateral_discount_pp?: number;
  /** Не больше этой доли стоимости залога */
  collateral_ltv?: number;
  /** Выручка в анкете выше оборотов на эту долю — просим выписку */
  turnover_mismatch_info_request?: number;
  /** Просрочка в БКИ от стольких дней — стоп-фактор */
  stop_overdue_days?: number;
  /** Зонтичное поручительство Корпорации МСП */
  umbrella?: PolicyParamsUmbrella;
  /** Суммы в контрпредложениях округляем вниз до шага */
  amount_step_rub?: number;
  /** Сколько причин показывать клиенту */
  max_client_reasons?: number;
  /** Срок ответа на дозапрос конвейера */
  info_request_due_days?: number;
}
