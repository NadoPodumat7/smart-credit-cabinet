import { isAxiosError } from 'axios'

/** Тело ошибки по RFC 9457 (application/problem+json), формат согласуем с Backend Core. */
export interface ProblemDetails {
  type?: string
  title?: string
  status?: number
  detail?: string
  /** Машиночитаемый код ошибки, например APPLICATION_VERSION_CONFLICT */
  code?: string
  /** Ошибки по полям формы для 422 */
  errors?: { field: string; message: string }[]
  correlation_id?: string
}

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

  get isValidation() {
    return this.status === 422
  }

  /** Ошибки по полям в формате Form.setFields из antd */
  get fieldErrors() {
    return (this.problem.errors ?? []).map((e) => ({ name: e.field.split('.'), errors: [e.message] }))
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

/** Понятный пользователю текст. Тексты потом переедут в copy/ru.json. */
export function describeError(error: ApiError): { title: string; description?: string } {
  const detail = error.problem.detail
  switch (true) {
    case error.isNetwork:
      return {
        title: 'Нет связи с сервером',
        description: 'Проверьте интернет и попробуйте ещё раз. Введённые данные не потеряются.',
      }
    case error.status === 401:
      return { title: 'Сессия закончилась', description: 'Войдите снова.' }
    case error.status === 403:
      return { title: 'Нет доступа', description: 'У вашей роли нет прав на это действие.' }
    case error.status === 404:
      return { title: 'Не нашли', description: detail ?? 'Возможно, объект удалён или ссылка устарела.' }
    case error.isConflict:
      return {
        title: 'Данные уже изменились',
        description: detail ?? 'Пока вы работали, заявку обновили. Обновите страницу и повторите действие.',
      }
    case error.isValidation:
      return { title: 'Проверьте поля формы', description: detail }
    case error.status >= 500:
      return {
        title: 'Сервис временно недоступен',
        description: 'Мы уже видим ошибку. Попробуйте через минуту.',
      }
    default:
      return { title: error.problem.title ?? 'Что-то пошло не так', description: detail }
  }
}
