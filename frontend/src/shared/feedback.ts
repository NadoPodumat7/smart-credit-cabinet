import type { MessageInstance } from 'antd/es/message/interface'
import type { NotificationInstance } from 'antd/es/notification/interface'

// Мост к уведомлениям antd для кода вне React-дерева (QueryClient, axios).
// Статические message/notification не видят тему, поэтому экземпляры отдаёт <FeedbackBridge>.
let messageApi: MessageInstance | null = null
let notificationApi: NotificationInstance | null = null

export function bindFeedback(message: MessageInstance, notification: NotificationInstance) {
  messageApi = message
  notificationApi = notification
}

export function notifyError(title: string, description?: string) {
  notificationApi?.error({ message: title, description, placement: 'topRight' })
}

export function notifySuccess(text: string) {
  messageApi?.success(text)
}
