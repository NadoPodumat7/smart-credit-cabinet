/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Actor } from './actor';
import type { Application } from './application';
import type { Decision } from './decision';
import type { Document } from './document';
import type { DossierAvailableActionsItem } from './dossierAvailableActionsItem';
import type { DossierFeatures } from './dossierFeatures';
import type { ExternalCheck } from './externalCheck';
import type { InfoRequest } from './infoRequest';
import type { ScoreResult } from './scoreResult';
import type { SlaState } from './slaState';
import type { StatusTransition } from './statusTransition';

export interface Dossier {
  application: Application;
  assignee?: Actor | null;
  sla?: SlaState;
  sla_due_at?: string;
  external_checks?: ExternalCheck[];
  /** Снапшот признаков на момент скоринга (схема — risk/features.py) */
  features?: DossierFeatures;
  score?: ScoreResult | null;
  /** Что предлагал движок (для MANUAL_REVIEW — его вариант до ручного решения) */
  recommendation?: Decision | null;
  /** Все решения по заявке, старые сверху */
  decisions?: Decision[];
  info_requests?: InfoRequest[];
  documents?: Document[];
  history: StatusTransition[];
  /**
     * Резюме досье от LLM (Could)
     * @nullable
     */
  ai_summary?: string | null;
  available_actions?: DossierAvailableActionsItem[];
}
