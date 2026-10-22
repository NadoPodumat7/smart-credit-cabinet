import { createBrowserRouter, Navigate } from 'react-router-dom'
import {
  ApplicationFormPage,
  ApplicationPage,
  ApplicationsPage,
  ProductsPage,
  WizardPage,
} from '@/client/pages'
import { BankApplicationPage, PolicyPage, QueuePage } from '@/bank/pages'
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
              { path: 'products', element: <ProductsPage /> },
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
              {
                path: 'admin',
                element: <RequireRole roles={['ADMIN']} />,
                children: [{ path: 'policy', element: <PolicyPage /> }],
              },
            ],
          },
        ],
      },
      { path: '403', element: <ForbiddenPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
