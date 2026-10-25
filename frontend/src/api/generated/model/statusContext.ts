/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ExternalSource } from './externalSource';

/**
 * Значения плейсхолдеров из copy/ru.json → status.{STATUS}, имена ключей совпадают с плейсхолдерами. Заполняются только нужные текущему статусу.
 */
export interface StatusContext {
  /** INFO_REQUESTED — что нужно (коды дозапросов) */
  what?: string[];
  /** INFO_REQUESTED */
  due_date?: string;
  source?: ExternalSource;
  /** APPROVED */
  expires_at?: string;
  /** DISBURSED, рубли */
  amount?: number;
  /** DISBURSED */
  account_mask?: string;
  /** DISBURSED */
  first_payment_date?: string;
  /** REJECTED */
  retry_days?: number;
}
