import { createBrowserRouter, Navigate } from 'react-router-dom'
import { ApplicationFormPage, WizardPage } from '@/client/pages'
import { ApplicationPage } from '@/client/application/ApplicationPage'
import { ApplicationsPage } from '@/client/ApplicationsPage'
import { BankApplicationPage, QueuePage } from '@/bank/pages'
import { RequireRole } from '@/shared/auth/RequireRole'
import { BankLayout } from '@/shared/layouts/BankLayout'
import { ClientLayout } from '@/shared/layouts/ClientLayout'
import { LoginPage } from '@/shared/pages/LoginPage'
import { ForbiddenPage, NotFoundPage, RouteErrorPage } from '@/shared/pages/StatusPages'

export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  {
    errorElement: <RouteErrorPage />,
    children: [
      {
        element: <RequireRole roles={['CLIENT']} />,
        children: [
          {
            element: <ClientLayout />,
            children: [
              { index: true, element: <WizardPage /> },
              // Продукты выбираются в мастере и карточками в анкете — старые ссылки ведут туда
              { path: 'products', element: <Navigate to="/" replace /> },
              { path: 'applications', element: <ApplicationsPage /> },
              { path: 'applications/new', element: <ApplicationFormPage /> },
              { path: 'applications/:id/edit', element: <ApplicationFormPage /> },
              { path: 'applications/:id', element: <ApplicationPage /> },
            ],
          },
        ],
      },
      {
        path: 'bank',
        element: <RequireRole roles={['UNDERWRITER', 'ADMIN']} />,
        children: [
          {
            element: <BankLayout />,
            children: [
              { index: true, element: <Navigate to="queue" replace /> },
              { path: 'queue', element: <QueuePage /> },
              { path: 'applications/:id', element: <BankApplicationPage /> },
              { path: 'admin/*', element: <Navigate to="/bank/queue" replace /> },
            ],
          },
        ],
      },
      { path: '403', element: <ForbiddenPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
