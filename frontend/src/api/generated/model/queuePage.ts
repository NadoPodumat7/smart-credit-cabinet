/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { QueueItem } from './queueItem';

export interface QueuePage {
  items: QueueItem[];
  total: number;
}
