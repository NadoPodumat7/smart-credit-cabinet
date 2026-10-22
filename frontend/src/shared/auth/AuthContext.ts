import { createContext } from 'react'
import type { Session } from './session'

export interface AuthValue {
  session: Session | null
  signIn: (session: Session) => void
  signOut: () => void
}

export const AuthContext = createContext<AuthValue | null>(null)
