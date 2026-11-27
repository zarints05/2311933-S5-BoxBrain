// One user, for admins (/admin/users/:id): their details, boxes, households, open sign-ins and
// recent activity, with change role, ban / unban and "log out everywhere".

import { ArrowLeftOutlined } from "@ant-design/icons"
import { App as AntApp, Button, Empty, Result, Select, Spin, Table, Tag } from "antd"
import { useCallback, useEffect, useState } from "react"
import { Link, useParams } from "react-router"
import { adminUser, banUser, setRole, signOutUser, unbanUser } from "../api"
import ReasonModal from "../components/admin/ReasonModal"
import PageTitle from "../components/PageTitle"
import { when } from "../helpers"
import { useSession } from "../session"
import type { AdminUserDetail, EventRow } from "../types"

export default function AdminUserPage() {
  const userId = Number(useParams().id)
  const { user: me } = useSession()
  const { message } = AntApp.useApp()
  const [detail, setDetail] = useState<AdminUserDetail | null>(null)
  const [error, setError] = useState("")
  const [asking, setAsking] = useState(false)

  const load = useCallback(() => {
    adminUser(userId)
      .then(setDetail)
      .catch((err) => setError(err.message))
  }, [userId])
  useEffect(load, [load])

  async function attempt(action: () => Promise<unknown>, done: string) {
    try {
      await action()
      message.success(done)
      load()
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  if (error) return <Result status="404" title={error} extra={<Link to="/admin">Back to admin</Link>} />
  if (!detail) return <Spin size="large" style={{ display: "block", marginTop: 80 }} />

  const { user } = detail
  const isMe = user.id === me?.id

  return (
    <>
      <Link to="/admin" className="back-link">
        <ArrowLeftOutlined /> All users
      </Link>
      <PageTitle title={user.name} text={user.email} />

      <div className="panel" style={{ marginBottom: 20 }}>
        <dl className="facts">
          <dt>Role</dt>
          <dd>
            <Select
              size="small"
              value={user.role}
              disabled={isMe}
              options={[{ value: "user" }, { value: "admin" }]}
              onChange={(role) => attempt(() => setRole(user.id, role), `${user.name} is now ${role}`)}
            />
            {isMe && <span className="muted"> You can't change your own role.</span>}
          </dd>
          <dt>Status</dt>
          <dd>{user.banned ? <Tag color="red">banned: {user.ban_reason}</Tag> : <Tag color="green">active</Tag>}</dd>
          <dt>Joined</dt>
          <dd>{when(user.joined_at)}</dd>
          <dt>Wrong passwords</dt>
          <dd>
            {user.failed_logins} in a row{user.locked_until && ` · locked until ${when(user.locked_until)}`}
          </dd>
        </dl>
        <div className="panel-buttons">
          {user.banned ? (
            <Button onClick={() => attempt(() => unbanUser(user.id), `${user.name} is unbanned`)}>Unban</Button>
          ) : (
            user.role === "user" && (
              <Button danger onClick={() => setAsking(true)}>
                Ban
              </Button>
            )
          )}
          <Button onClick={() => attempt(() => signOutUser(user.id), `${user.name} is logged out on every device`)}>
            Log out everywhere
          </Button>
        </div>
      </div>

      <div className="admin-two" style={{ marginBottom: 20 }}>
        <div className="panel">
          <h3>Boxes ({detail.boxes.length})</h3>
          {detail.boxes.length === 0 ? (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No boxes" />
          ) : (
            <ul className="plain-list">
              {detail.boxes.map((box) => (
                <li key={box.id}>
                  <Link to={`/boxes/${box.id}`}>
                    Box {box.number} · {box.label}
                  </Link>{" "}
                  <span className="muted">{box.location}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="panel">
          <h3>Households ({detail.households.length})</h3>
          {detail.households.length === 0 ? (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No households" />
          ) : (
            <ul className="plain-list">
              {detail.households.map((h) => (
                <li key={h.id}>
                  <Link to={`/households/${h.id}`}>{h.name}</Link> {h.is_owner ? <Tag color="purple">owner</Tag> : <Tag>member</Tag>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="panel" style={{ marginBottom: 20 }}>
        <h3>Logged in on</h3>
        <Table
          rowKey="id"
          size="small"
          pagination={false}
          dataSource={detail.sign_ins}
          scroll={{ x: true }}
          locale={{ emptyText: "Not logged in anywhere" }}
          columns={[
            { title: "Browser", dataIndex: "browser" },
            { title: "IP", dataIndex: "ip" },
            { title: "Started", render: (s: { started_at: string }) => when(s.started_at) },
            { title: "Last used", render: (s: { last_used_at: string }) => when(s.last_used_at) },
          ]}
        />
      </div>

      <div className="panel">
        <h3>
          Recent activity <Link to={`/admin?tab=activity&user=${user.id}`} className="small-link">All activity</Link>
        </h3>
        <Table
          rowKey="id"
          size="small"
          pagination={false}
          dataSource={detail.events}
          scroll={{ x: true }}
          locale={{ emptyText: "Nothing yet" }}
          columns={[
            { title: "Time", render: (e: EventRow) => when(e.at) },
            { title: "Event", render: (e: EventRow) => <Tag>{e.kind.replace(/_/g, " ")}</Tag> },
            { title: "Details", dataIndex: "note" },
            { title: "IP", dataIndex: "ip" },
            { title: "Browser", dataIndex: "browser" },
          ]}
        />
      </div>

      <ReasonModal
        open={asking}
        title={`Ban ${user.name}?`}
        onCancel={() => setAsking(false)}
        onOk={(reason) => {
          setAsking(false)
          attempt(() => banUser(user.id, reason), `${user.name} is banned and logged out`)
        }}
      />
    </>
  )
}
