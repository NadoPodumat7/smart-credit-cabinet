/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationForm } from './applicationForm';
import type { VersionedCommand } from './versionedCommand';

export type ApplicationPatch = VersionedCommand & ApplicationForm;
