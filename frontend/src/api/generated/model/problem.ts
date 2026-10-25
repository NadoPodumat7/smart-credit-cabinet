/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import type { FieldError } from './fieldError';
import type { ProblemCode } from './problemCode';

/**
 * RFC 9457. `code` — машинный код, текст по нему берёт фронтенд.
 */
export interface Problem {
  type?: string;
  title: string;
  status: number;
  detail?: string;
  code: ProblemCode;
  correlation_id?: string;
  errors?: FieldError[];
}
