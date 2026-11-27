// The frame around every page, the colours, and which page shows for which URL.
// The guards (OnlyLoggedIn, OnlyAdmins) only decide what the browser shows;
// the server checks the same rules again on every request.

import { App as AntApp, ConfigProvider, Result, Spin, theme } from "antd"
import { useState, type ReactNode } from "react"
import { BrowserRouter, Navigate, Route, Routes } from "react-router"
import TopBar from "./components/TopBar"
import AdminPage from "./pages/AdminPage"
import AdminUserPage from "./pages/AdminUserPage"
import BoxPage from "./pages/BoxPage"
import HomePage from "./pages/HomePage"
import HouseholdPage from "./pages/HouseholdPage"
import HouseholdsPage from "./pages/HouseholdsPage"
import LoginPage from "./pages/LoginPage"
import ProfilePage from "./pages/ProfilePage"
import SignupPage from "./pages/SignupPage"
import { SessionProvider, useSession } from "./session"

function OnlyLoggedIn({ children }: { children: ReactNode }) {
  const { user } = useSession()
  return user ? children : <Navigate to="/login" replace />
}

function OnlyAdmins({ children }: { children: ReactNode }) {
  const { user } = useSession()
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== "admin") return <Result status="403" title="Admins only" subTitle="You don't have access to this page." />
  return children
}

function Pages() {
  const { checking } = useSession()
  if (checking) return <Spin size="large" style={{ display: "block", marginTop: 120 }} />

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/" element={<OnlyLoggedIn><HomePage /></OnlyLoggedIn>} />
      <Route path="/boxes/:id" element={<OnlyLoggedIn><BoxPage /></OnlyLoggedIn>} />
      <Route path="/households" element={<OnlyLoggedIn><HouseholdsPage /></OnlyLoggedIn>} />
      <Route path="/households/:id" element={<OnlyLoggedIn><HouseholdPage /></OnlyLoggedIn>} />
      <Route path="/profile" element={<OnlyLoggedIn><ProfilePage /></OnlyLoggedIn>} />
      <Route path="/admin" element={<OnlyAdmins><AdminPage /></OnlyAdmins>} />
      <Route path="/admin/users/:id" element={<OnlyAdmins><AdminUserPage /></OnlyAdmins>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  const [darkMode, setDarkMode] = useState(false)

  const antdTheme = {
    algorithm: darkMode ? theme.darkAlgorithm : theme.defaultAlgorithm,
    token: {
      colorPrimary: darkMode ? "#8b87ff" : "#4f46e5",
      colorLink: darkMode ? "#8b87ff" : "#4f46e5",
      colorInfo: darkMode ? "#8b87ff" : "#4f46e5",
      borderRadius: 12,
      fontFamily: "'Nunito', system-ui, sans-serif",
      colorBgContainer: darkMode ? "#221d2c" : "#ffffff",
      colorBgElevated: darkMode ? "#2a2436" : "#ffffff",
    },
  }

  return (
    <ConfigProvider theme={antdTheme}>
      <AntApp>
        <BrowserRouter>
          <SessionProvider>
            <div className={darkMode ? "app dark" : "app"} style={{ minHeight: "100vh" }}>
              <TopBar darkMode={darkMode} onToggleDarkMode={() => setDarkMode(!darkMode)} />
              <main className="page">
                <Pages />
              </main>
              <footer className="footer">BoxBrain · never open five boxes to find one thing</footer>
            </div>
          </SessionProvider>
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  )
}
