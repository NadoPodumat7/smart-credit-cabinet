/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { Company } from './company';
import type { OrgRole } from './orgRole';
import type { UserRole } from './userRole';

export interface Me {
  id: string;
  login: string;
  full_name: string;
  role: UserRole;
  /** Роль в организации; у сотрудников банка — null */
  org_role?: OrgRole | null;
  /** Только для клиента */
  organization?: Company | null;
}
