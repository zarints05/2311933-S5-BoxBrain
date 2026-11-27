// Admin (/admin). Only admins get here (OnlyAdmins in App.tsx), and every /api/v1/admin
// request is checked again on the server with needs(Right....) from permissions.py.
// The open tab is kept in the URL (?tab=users), so a reload or a shared link opens the same tab.

import { InboxOutlined, StopOutlined, TeamOutlined, UserOutlined } from "@ant-design/icons"
import { Tabs } from "antd"
import { useEffect, useState, type ReactNode } from "react"
import { useSearchParams } from "react-router"
import { adminStats } from "../api"
import ActivityTab from "../components/admin/ActivityTab"
import ContentTab from "../components/admin/ContentTab"
import SecurityTab from "../components/admin/SecurityTab"
import UsersTab from "../components/admin/UsersTab"
import PageTitle from "../components/PageTitle"
import type { AdminStats } from "../types"

const TILES: { key: keyof AdminStats; week?: keyof AdminStats; label: string; colour: string; icon: ReactNode }[] = [
  { key: "users", week: "new_users_7d", label: "Users", colour: "purple", icon: <UserOutlined /> },
  { key: "banned", label: "Banned", colour: "orange", icon: <StopOutlined /> },
  { key: "boxes", week: "new_boxes_7d", label: "Boxes", colour: "teal", icon: <InboxOutlined /> },
  { key: "households", week: "new_households_7d", label: "Households", colour: "purple", icon: <TeamOutlined /> },
]

const TABS = ["users", "content", "activity", "security"]

export default function AdminPage() {
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [params, setParams] = useSearchParams()
  const tab = TABS.includes(params.get("tab") ?? "") ? params.get("tab")! : "users"

  useEffect(() => {
    adminStats().then(setStats).catch(() => setStats(null))
  }, [])

  return (
    <>
      <PageTitle title="Admin" text="Users, boxes, households and everything that happened." />

      {/* The same number tiles as the home page, with what is new this week */}
      <div className="tiles">
        {TILES.map((tile) => (
          <div key={tile.key} className={`tile ${tile.colour}`}>
            <span className="tile-icon">{tile.icon}</span>
            <span>
              <span className="tile-number">{stats ? stats[tile.key] : "–"}</span>
              <span className="tile-label">{tile.label}</span>
              {stats && tile.week && <span className="tile-week">+{stats[tile.week]} in the last 7 days</span>}
            </span>
          </div>
        ))}
      </div>
      {stats && (
        <p className="admin-facts">
          {stats.admins} admin(s) · {stats.open_sign_ins} open sign-in(s) · {stats.failed_logins_24h} failed login(s) in the last 24 hours
        </p>
      )}

      <div className="panel">
        <Tabs
          activeKey={tab}
          onChange={(key) => setParams({ tab: key })}
          destroyOnHidden
          items={[
            { key: "users", label: "Users", children: <UsersTab /> },
            { key: "content", label: "Boxes and households", children: <ContentTab /> },
            { key: "activity", label: "Activity log", children: <ActivityTab /> },
            { key: "security", label: "Security", children: <SecurityTab /> },
          ]}
        />
      </div>
    </>
  )
}
