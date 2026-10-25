/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { FieldErrorCode } from './fieldErrorCode';
import type { FieldErrorParams } from './fieldErrorParams';

export interface FieldError {
  /** Путь к полю через точку, например `consents.bki` */
  field: string;
  code: FieldErrorCode;
  /** Значения плейсхолдеров текста copy/ru.json → errors.{code} */
  params?: FieldErrorParams;
}
