/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationAvailableActionsItem } from './applicationAvailableActionsItem';
import type { ApplicationForm } from './applicationForm';
import type { ApplicationSummary } from './applicationSummary';
import type { ClientDecision } from './clientDecision';
import type { Company } from './company';
import type { InfoRequest } from './infoRequest';
import type { StatusContext } from './statusContext';

export type Application = ApplicationSummary & ApplicationForm & ({
  organization?: Company;
  status_context?: StatusContext;
  submitted_at?: string;
  /** Решение для клиента, если оно есть */
  decision?: ClientDecision | null;
  open_info_requests?: InfoRequest[];
  /** Что текущий пользователь может сделать сейчас (с учётом роли в организации) — фронт показывает только эти кнопки */
  available_actions?: ApplicationAvailableActionsItem[];
});
