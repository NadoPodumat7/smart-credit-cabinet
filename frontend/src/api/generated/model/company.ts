/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { CompanySource } from './companySource';
import type { CompanyStatus } from './companyStatus';
import type { CompanyType } from './companyType';
import type { Inn } from './inn';

/**
 * Реквизиты из ЕГРЮЛ/ЕГРИП, источник помечается в анкете «Из ЕГРЮЛ»
 */
export interface Company {
  inn: Inn;
  /** LLC — ООО, IE — ИП */
  type: CompanyType;
  name: string;
  /** @pattern ^(\d{13}|\d{15})$ */
  ogrn?: string;
  kpp?: string;
  registration_date?: string;
  status?: CompanyStatus;
  address?: string;
  director?: string;
  okved_main?: string;
  okved_name?: string;
  source?: CompanySource;
}
