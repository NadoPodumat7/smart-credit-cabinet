/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type StreamApplicationEventsParams = {
/**
 * JWT для EventSource, который не умеет заголовок Authorization
 */
access_token?: string;
/**
 * Продолжить после этого события; то же, что заголовок Last-Event-ID
 */
last_event_id?: number;
};
