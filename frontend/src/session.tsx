// Who is logged in, for every page: const { user } = useSession()
//
// When the app starts we try the saved refresh token (restoreLogin). Until that answers,
// `checking` is true and App shows a spinner, so a logged-in person never sees the
// logged-out page flash first.

import { createContext, useContext, useEffect, useState, type ReactNode } from "react"
import * as api from "./api"
import type { User } from "./types"

type Session = {
  user: User | null
  checking: boolean
  logIn: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logOut: () => Promise<void>
  setUser: (user: User) => void
}

const SessionContext = createContext<Session | null>(null)

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    api.whenLoggedOut(() => setUser(null)) // the server ended our session (expired, banned...)
    api
      .restoreLogin()
      .then(setUser)
      .finally(() => setChecking(false))
  }, [])

  const session: Session = {
    user,
    checking,
    logIn: async (email, password) => setUser(await api.login(email, password)),
    register: async (name, email, password) => setUser(await api.register(name, email, password)),
    logOut: async () => {
      await api.logout()
      setUser(null)
    },
    setUser,
  }
  return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>
}

export function useSession(): Session {
  const session = useContext(SessionContext)
  if (!session) throw new Error("useSession must be used inside <SessionProvider>")
  return session
}
