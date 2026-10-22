import { useParams } from 'react-router-dom'
import { PagePlaceholder } from '@/shared/ui/PagePlaceholder'

// Заглушки экранов кабинета клиента. Каждый экран переедет в свой файл по мере готовности.

export function WizardPage() {
  return (
    <PagePlaceholder
      title="Что нужно вашему бизнесу?"
      description="3–4 простых вопроса: задача, сумма, срок, есть ли залог. В конце — подходящий продукт и объяснение, почему именно он."
      eta="чт вечер"
    />
  )
}

export function ProductsPage() {
  return (
    <PagePlaceholder
      title="Кредитные продукты"
      description="Экспресс-кредит, овердрафт, кредитная линия и кредит на развитие с калькулятором платежа."
      eta="чт вечер"
    />
  )
}

export function ApplicationsPage() {
  return (
    <PagePlaceholder
      title="Мои заявки"
      description="Все заявки организации: черновики, на рассмотрении и завершённые."
      eta="пт"
    />
  )
}

export function ApplicationFormPage() {
  const { id } = useParams()
  return (
    <PagePlaceholder
      title={id ? 'Продолжить заявку' : 'Новая заявка'}
      description="Анкета по шагам: ИНН заполнит данные из ЕГРЮЛ, черновик сохраняется автоматически, у каждого поля есть подсказка."
      eta="пт до 13:00"
    />
  )
}

export function ApplicationPage() {
  const { id } = useParams()
  return (
    <PagePlaceholder
      title={`Заявка ${id ?? ''}`}
      description="Что сейчас, что дальше и когда. Здесь же результат, дозапрос, оферта и подписание."
      eta="пт–сб"
    />
  )
}
