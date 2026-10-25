/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Текст — copy/ru.json → errors.{code}. В скобках — какие `params` приходят.
 * REQUIRED — поле не заполнено; INVALID_FORMAT — не тот формат;
 * INN_CHECKSUM, OGRN_CHECKSUM — ошибка контрольной суммы;
 * AMOUNT_BELOW_MIN ({min}), AMOUNT_ABOVE_MAX ({max}) — сумма вне лимитов продукта;
 * TERM_BELOW_MIN ({min}), TERM_ABOVE_MAX ({max}) — срок вне лимитов продукта;
 * BUSINESS_AGE_SHORT ({min}) — бизнес моложе минимума продукта, месяцев;
 * COLLATERAL_REQUIRED — продукт требует залог; CONSENT_MISSING — нет согласия;
 * PRODUCT_UNAVAILABLE — продукт неактивен; TOO_LONG ({max}) — текст длиннее, символов;
 * INFO_REQUEST_EMPTY — ответ на дозапрос без текста и документов;
 * FILE_TYPE_NOT_ALLOWED — не PDF/JPG/PNG.
 */
export type FieldErrorCode = typeof FieldErrorCode[keyof typeof FieldErrorCode];


export const FieldErrorCode = {
  REQUIRED: 'REQUIRED',
  INVALID_FORMAT: 'INVALID_FORMAT',
  INN_CHECKSUM: 'INN_CHECKSUM',
  OGRN_CHECKSUM: 'OGRN_CHECKSUM',
  AMOUNT_BELOW_MIN: 'AMOUNT_BELOW_MIN',
  AMOUNT_ABOVE_MAX: 'AMOUNT_ABOVE_MAX',
  TERM_BELOW_MIN: 'TERM_BELOW_MIN',
  TERM_ABOVE_MAX: 'TERM_ABOVE_MAX',
  BUSINESS_AGE_SHORT: 'BUSINESS_AGE_SHORT',
  COLLATERAL_REQUIRED: 'COLLATERAL_REQUIRED',
  CONSENT_MISSING: 'CONSENT_MISSING',
  PRODUCT_UNAVAILABLE: 'PRODUCT_UNAVAILABLE',
  TOO_LONG: 'TOO_LONG',
  INFO_REQUEST_EMPTY: 'INFO_REQUEST_EMPTY',
  FILE_TYPE_NOT_ALLOWED: 'FILE_TYPE_NOT_ALLOWED',
} as const;
