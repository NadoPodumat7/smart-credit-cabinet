import dayjs from 'dayjs'

// Деньги в API — целые рубли, даты — ISO 8601. Формат один на весь кабинет.

const number = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 })
const percent = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 2 })

/** 1500000 → «1 500 000» — для подстановки в тексты, где «₽» уже стоит */
export function formatNumber(value: number) {
  return number.format(value)
}

/** 1500000 → «1 500 000 ₽» */
export function formatRub(value: number) {
  return `${number.format(value)} ₽`
}

/** 18.5 → «18,5 %» */
export function formatPercent(value: number) {
  return `${percent.format(value)} %`
}

/** 24 → «24 мес.» */
export function formatMonths(value: number) {
  return `${value} мес.`
}

/** «25 октября 2026» */
export function formatDate(value: string) {
  return dayjs(value).format('D MMMM YYYY')
}

/** «25 окт., 14:05» */
export function formatDateTime(value: string) {
  return dayjs(value).format('D MMM, HH:mm')
}
