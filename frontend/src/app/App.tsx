import { App as AntApp, ConfigProvider } from 'antd'
import ruRU from 'antd/locale/ru_RU'
import dayjs from 'dayjs'
import 'dayjs/locale/ru'
import { QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider } from 'react-router-dom'
import { queryClient } from '@/api/queryClient'
import { AuthProvider } from '@/shared/auth/AuthProvider'
import { FeedbackBridge } from '@/shared/FeedbackBridge'
import { router } from './router'
import { theme } from './theme'

dayjs.locale('ru')

export function App() {
  return (
    <ConfigProvider locale={ruRU} theme={theme}>
      <AntApp>
        <FeedbackBridge />
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <RouterProvider router={router} />
          </AuthProvider>
        </QueryClientProvider>
      </AntApp>
    </ConfigProvider>
  )
}
