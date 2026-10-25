/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { DocumentKind } from './documentKind';

export type UploadDocumentBody = {
  file: Blob | File;
  kind: DocumentKind;
  /** Если документ — ответ на дозапрос */
  info_request_id?: string;
};
