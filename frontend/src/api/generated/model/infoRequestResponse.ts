/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { VersionedCommand } from './versionedCommand';

export type InfoRequestResponse = VersionedCommand & {
  /** @maxLength 2000 */
  text?: string;
  document_ids?: string[];
};
