import type { CollageScene } from './Collage'

/** Какая сцена подходит статусу заявки; null — показываем счётную машинку или ничего */
export function sceneForStatus(status: string): CollageScene | null {
  switch (status) {
    case 'APPROVED':
    case 'COUNTER_OFFER':
    case 'OFFER_ACCEPTED':
      return 'document'
    case 'INFO_REQUESTED':
      return 'question'
    // Заявку изучает специалист — человек за столом, а не машинка
    case 'MANUAL_REVIEW':
      return 'desk'
    case 'SIGNING':
    case 'SIGNED':
      return 'signature'
    case 'DISBURSED':
      return 'growth'
    case 'REJECTED':
    case 'CANCELLED':
    case 'EXPIRED':
    case 'OFFER_DECLINED':
      return 'pause'
    default:
      return null
  }
}
