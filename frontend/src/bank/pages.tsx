import { useParams } from 'react-router-dom'
import { PagePlaceholder } from '@/shared/ui/PagePlaceholder'

// Заглушки экранов кабинета сотрудника. Папка bank/ самостоятельная:
// при отставании фронта её целиком забирают Platform или Risk & AI.

export function QueuePage() {
  return (
    <PagePlaceholder
      title="Очередь заявок"
      description="Таблица с фильтрами по статусу, индикатор SLA и кнопка «Взять в работу»."
      eta="пт"
    />
  )
}

export function BankApplicationPage() {
  const { id } = useParams()
  return (
    <PagePlaceholder
      title={`Карточка заявки ${id ?? ''}`}
      description="Анкета, данные источников, скоринг с вкладом факторов, рекомендация движка, история статусов, решение и дозапрос."
      eta="сб"
    />
  )
}

export function PolicyPage() {
  return (
    <PagePlaceholder
      title="Кредитная политика"
      description="Пороги рейтингов, лимиты и ставки по продуктам. Версия политики сохраняется в каждом решении."
      eta="вс"
    />
  )
}
