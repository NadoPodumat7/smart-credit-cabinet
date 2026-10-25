import { hasCopy, t } from '@/copy'

/** Причина для сотрудника: copy/ru.json → reason_codes.{code}.bank, иначе сам код */
export function reasonText(code: string) {
  if (hasCopy(`reason_codes.${code}.bank`)) return t(`reason_codes.${code}.bank`)
  // В истории дозапрос пишется кодом того, что просили: VEHICLE_PASSPORT, ответ — ANSWERED_VEHICLE_PASSPORT
  const answered = code.startsWith('ANSWERED_')
  const what = answered ? code.slice('ANSWERED_'.length) : code
  if (hasCopy(`info_request.what.${what}`)) {
    const text = t(`info_request.what.${what}`)
    return answered ? `ответ: ${text}` : `запрос: ${text}`
  }
  return valueText(code)
}

// Значения из ответов источников и признаков. Пока здесь — передать капитану в ru.json
const VALUES: Record<string, string> = {
  ACTIVE: 'действует',
  LIQUIDATING: 'ликвидируется',
  LIQUIDATED: 'ликвидирована',
  CLEAN: 'без просрочек',
  NONE: 'нет истории',
  OVERDUE_LT30: 'просрочки до 30 дней',
  OVERDUE_30P: 'просрочки 30+ дней',
  LOW: 'низкий',
  MEDIUM: 'средний',
  HIGH: 'высокий',
  SKIPPED_STOP_FACTOR: 'скоринг пропущен: стоп-фактор',
}

/** Код значения по-русски: `CLEAN`, `clean` → «без просрочек»; неизвестный — как есть */
export function valueText(value: unknown) {
  const raw = String(value ?? '—')
  return VALUES[raw.toUpperCase()] ?? raw
}
