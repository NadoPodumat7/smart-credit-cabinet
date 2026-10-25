/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { HealthStatusDb } from './healthStatusDb';
import type { HealthStatusStatus } from './healthStatusStatus';

export interface HealthStatus {
  status: HealthStatusStatus;
  db?: HealthStatusDb;
}
