import { App } from 'antd'
import { bindFeedback } from './feedback'

/** Отдаёт экземпляры message и notification из <App> в shared/feedback */
export function FeedbackBridge() {
  const { message, notification } = App.useApp()
  bindFeedback(message, notification)
  return null
}
