/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ExternalCheckCircuitBreaker } from './externalCheckCircuitBreaker';
import type { ExternalCheckData } from './externalCheckData';
import type { ExternalCheckStatus } from './externalCheckStatus';
import type { ExternalSource } from './externalSource';

export interface ExternalCheck {
  source: ExternalSource;
  status: ExternalCheckStatus;
  attempts?: number;
  latency_ms?: number;
  circuit_breaker?: ExternalCheckCircuitBreaker;
  /** @nullable */
  received_at?: string | null;
  /** @nullable */
  error?: string | null;
  /** Нормализованный ответ источника; ПД маскируются по роли */
  data?: ExternalCheckData;
}
