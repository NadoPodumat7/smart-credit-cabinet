/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { VersionedCommand } from './versionedCommand';

export type SignRequest = VersionedCommand & {
  /** @pattern ^\d{6}$ */
  code: string;
};
