/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { ApplicationStatus } from './applicationStatus';
import type { GetQueueAssignee } from './getQueueAssignee';
import type { ProductCode } from './productCode';
import type { SlaState } from './slaState';

export type GetQueueParams = {
/**
 * Фильтр по статусам; по умолчанию MANUAL_REVIEW и INFO_REQUESTED
 */
status?: ApplicationStatus[];
product?: ProductCode;
/**
 * `me` — только мои, `none` — свободные
 */
assignee?: GetQueueAssignee;
sla?: SlaState;
/**
 * @minimum 1
 * @maximum 100
 */
limit?: number;
/**
 * @minimum 0
 */
offset?: number;
};
