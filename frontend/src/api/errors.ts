import { isAxiosError } from 'axios'
import { hasCopy, t } from '@/copy'
import type { FieldError, Problem, ProblemCode } from './generated/model'

/**
 * Тело ошибки по RFC 9457 (application/problem+json), схема Problem из backend/openapi.yaml.
 * Поля необязательные: без ответа сервера или от nginx (502, HTML) тела по контракту нет.
 */
export type ProblemDetails = Partial<Problem>

// Без кода в теле (обрыв связи, ответ nginx) код выводим из HTTP-статуса
const CODE_BY_STATUS: Record<number, ProblemCode> = {
  401: 'UNAUTHORIZED',
  403: 'FORBIDDEN',
  404: 'NOT_FOUND',
  413: 'PAYLOAD_TOO_LARGE',
}

// Плейсхолдеры с деньгами: в ru.json перед ними уже стоит «₽», здесь только разряды
const MONEY_PARAMS: Partial<Record<FieldError['code'], string[]>> = {
  AMOUNT_BELOW_MIN: ['min'],
  AMOUNT_ABOVE_MAX: ['max'],
}

const rub = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 })

export class ApiError extends Error {
  readonly status: number
  readonly problem: ProblemDetails

  constructor(status: number, problem: ProblemDetails) {
    super(problem.detail ?? problem.title ?? `HTTP ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.problem = problem
  }

  get isNetwork() {
    return this.status === 0
  }

  get isConflict() {
    return this.status === 409
  }

  /** Ошибки полей формы. 422 бывает и без них — IDEMPOTENCY_KEY_REUSED */
  get isValidation() {
    return this.code === 'VALIDATION_ERROR'
  }

  /** Машинный код из тела или по HTTP-статусу */
  get code(): ProblemCode {
    if (this.problem.code) return this.problem.code
    return CODE_BY_STATUS[this.status] ?? (this.status >= 500 ? 'INTERNAL_ERROR' : 'HTTP_ERROR')
  }

  /** Ошибки по полям в формате Form.setFields из antd: `collateral.0.type` → ['collateral', 0, 'type'] */
  get fieldErrors() {
    return (this.problem.errors ?? []).map((e) => ({
      name: e.field.split('.').map((part) => (/^\d+$/.test(part) ? Number(part) : part)),
      errors: [fieldErrorText(e)],
    }))
  }
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  if (isAxiosError(error)) {
    if (!error.response) return new ApiError(0, { title: 'Нет связи с сервером' })
    const data = error.response.data
    const problem: ProblemDetails =
      data && typeof data === 'object' ? (data as ProblemDetails) : { title: String(data ?? '') }
    return new ApiError(error.response.status, problem)
  }
  return new ApiError(-1, { title: error instanceof Error ? error.message : 'Неизвестная ошибка' })
}

/** Текст ошибки поля: copy/ru.json → errors.{code} с подстановкой params */
export function fieldErrorText({ code, params }: FieldError): string {
  if (!hasCopy(`errors.${code}`)) return t('errors.INVALID_FORMAT')
  const values: Record<string, string | number> = {}
  for (const [name, value] of Object.entries(params ?? {})) {
    if (typeof value === 'number') {
      values[name] = MONEY_PARAMS[code]?.includes(name) ? rub.format(value) : value
    } else if (typeof value === 'string') {
      values[name] = value
    }
  }
  return t(`errors.${code}`, values)
}

/** Понятный пользователю текст: copy/ru.json → errors.{code} */
export function describeError(error: ApiError): { title: string; description?: string } {
  if (error.isNetwork) {
    // Кода нет: до сервера запрос не дошёл
    return {
      title: 'Нет связи с сервером',
      description: 'Проверьте интернет и попробуйте ещё раз. Введённые данные не потеряются.',
    }
  }
  const { code } = error
  const title = hasCopy(`errors.${code}`) ? t(`errors.${code}`) : t('errors.HTTP_ERROR')
  // По correlation_id поддержка найдёт запрос в логах
  const id = error.problem.correlation_id
  return { title, description: id && error.status >= 500 ? `Код обращения: ${id}` : undefined }
}
