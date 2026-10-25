/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { DocumentExtractedFields } from './documentExtractedFields';
import type { DocumentKind } from './documentKind';

export interface Document {
  id: string;
  kind: DocumentKind;
  filename: string;
  content_type?: string;
  size_bytes: number;
  /** @nullable */
  info_request_id?: string | null;
  uploaded_at: string;
  /**
     * Распознанные поля (Could, OCR)
     * @nullable
     */
  extracted_fields?: DocumentExtractedFields;
}
