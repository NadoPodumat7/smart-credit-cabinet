// Проверки реквизитов на лету: ИНН, ОГРН, ОГРНИП. Владелец — капитан.
// Копия shared/validators.py: алгоритм и коды ошибок те же, менять обе версии вместе.
// Функции *Error возвращают код из FieldErrorCode (backend/openapi.yaml) или null;
// текст — t(`errors.${code}`) из copy/ru.json.

export type EntityType = 'LLC' | 'IE'
export type RequisiteErrorCode = 'REQUIRED' | 'INVALID_FORMAT' | 'INN_CHECKSUM' | 'OGRN_CHECKSUM'

const INN_LLC_WEIGHTS = [2, 4, 10, 3, 5, 9, 4, 6, 8]
const INN_IE_WEIGHTS_11 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
const INN_IE_WEIGHTS_12 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]

function checkDigit(digits: string, weights: number[]): number {
  return weights.reduce((sum, weight, i) => sum + Number(digits[i]) * weight, 0) % 11 % 10
}

function isDigits(value: string, ...lengths: number[]): boolean {
  return /^[0-9]+$/.test(value) && lengths.includes(value.length)
}

/** ИНН юрлица (10 цифр) или ИП (12 цифр) с верными контрольными цифрами */
export function isValidInn(value: string): boolean {
  if (isDigits(value, 10)) return checkDigit(value, INN_LLC_WEIGHTS) === Number(value[9])
  if (isDigits(value, 12)) {
    return (
      checkDigit(value, INN_IE_WEIGHTS_11) === Number(value[10]) &&
      checkDigit(value, INN_IE_WEIGHTS_12) === Number(value[11])
    )
  }
  return false
}

/** ОГРН юрлица: 13 цифр. 12 цифр без контрольной меньше 2^53, Number считает точно */
export function isValidOgrn(value: string): boolean {
  return isDigits(value, 13) && (Number(value.slice(0, 12)) % 11) % 10 === Number(value[12])
}

/** ОГРНИП индивидуального предпринимателя: 15 цифр */
export function isValidOgrnip(value: string): boolean {
  return isDigits(value, 15) && (Number(value.slice(0, 14)) % 13) % 10 === Number(value[14])
}

/** Тип по длине ИНН: 10 цифр — юрлицо, 12 — ИП. Контрольные суммы не проверяет */
export function entityTypeByInn(value: string): EntityType | null {
  if (isDigits(value, 10)) return 'LLC'
  if (isDigits(value, 12)) return 'IE'
  return null
}

export function innError(value: string): RequisiteErrorCode | null {
  if (!value) return 'REQUIRED'
  if (entityTypeByInn(value) === null) return 'INVALID_FORMAT'
  return isValidInn(value) ? null : 'INN_CHECKSUM'
}

/** ОГРН (13 цифр) или ОГРНИП (15 цифр) */
export function ogrnError(value: string): RequisiteErrorCode | null {
  if (!value) return 'REQUIRED'
  if (isDigits(value, 13)) return isValidOgrn(value) ? null : 'OGRN_CHECKSUM'
  if (isDigits(value, 15)) return isValidOgrnip(value) ? null : 'OGRN_CHECKSUM'
  return 'INVALID_FORMAT'
}
