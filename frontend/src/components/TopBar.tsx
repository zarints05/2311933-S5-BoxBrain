// The bar at the top. The links depend on the role, like the server's rules:
// logged out: Log in / Sign up.  user: Boxes, Households, profile.  admin: also Admin.

import { MoonOutlined, SunOutlined } from "@ant-design/icons"
import { Button, Tag } from "antd"
import { Link, NavLink, useNavigate } from "react-router"
import { useSession } from "../session"

type TopBarProps = {
  darkMode: boolean
  onToggleDarkMode: () => void
}

export default function TopBar({ darkMode, onToggleDarkMode }: TopBarProps) {
  const { user, logOut } = useSession()
  const navigate = useNavigate()

  return (
    <header className="top-bar">
      <Link to="/" className="logo">
        <span className="logo-box" />
        <span className="logo-text">BoxBrain</span>
      </Link>

      {user && (
        <nav className="nav">
          <NavLink to="/" end>Boxes</NavLink>
          <NavLink to="/households">Households</NavLink>
          {user.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
        </nav>
      )}

      <div className="top-right">
        {user ? (
          <>
            <Link to="/profile" className="who">
              {user.name} <Tag color={user.role === "admin" ? "gold" : "default"}>{user.role}</Tag>
            </Link>
            <Button
              size="small"
              onClick={async () => {
                await logOut()
                navigate("/login")
              }}
            >
              Log out
            </Button>
          </>
        ) : (
          <>
            <Link to="/login">Log in</Link>
            <Link to="/signup">Sign up</Link>
          </>
        )}
        <button className="mode-button" onClick={onToggleDarkMode} aria-label="Toggle dark mode">
          {darkMode ? <SunOutlined /> : <MoonOutlined />}
        </button>
      </div>
    </header>
  )
}
