// Тексты интерфейса из copy/ru.json в корне репозитория (контракт капитана и Risk & AI).
// Через glob, а не обычный import: пока файла нет, сборка не падает, а t() выводит ключ.
const modules = import.meta.glob<{ default: Record<string, unknown> }>('../../../copy/ru.json', {
  eager: true,
})
const dictionary: Record<string, unknown> = Object.values(modules)[0]?.default ?? {}

function lookup(key: string): unknown {
  return key.split('.').reduce<unknown>((node, part) => {
    if (node && typeof node === 'object') return (node as Record<string, unknown>)[part]
    return undefined
  }, dictionary)
}

/**
 * Текст по ключу вида `status.SUBMITTED.now`. Подстановки: t('offer.amount', { amount: '1 000 000 ₽' })
 * заменяет `{amount}`. Если текста нет — возвращает сам ключ, чтобы пропуск был виден на экране.
 */
export function t(key: string, params?: Record<string, string | number>): string {
  const value = lookup(key)
  if (typeof value !== 'string') return key
  if (!params) return value
  return value.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in params ? String(params[name]) : match,
  )
}

/** Есть ли текст для ключа — например, чтобы не показывать пустую подсказку */
export function hasCopy(key: string): boolean {
  return typeof lookup(key) === 'string'
}
