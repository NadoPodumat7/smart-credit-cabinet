/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * 10 цифр — юрлицо, 12 — ИП. Контрольные суммы проверяет shared/validators.py.
 * @pattern ^(\d{10}|\d{12})$
 */
export type Inn = string;
