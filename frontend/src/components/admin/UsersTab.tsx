// Admin -> Users: search, filters, pages, ban / unban one or many, change role, CSV.
// The buttons follow the server's rules (no Ban for admins, no role change for yourself),
// but the server checks them again on every request.

import { DownloadOutlined } from "@ant-design/icons"
import { App as AntApp, Button, Input, Select, Space, Table, Tag } from "antd"
import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router"
import { adminUsers, banMany, banUser, exportCsv, setRole, unbanMany, unbanUser } from "../../api"
import { when } from "../../helpers"
import { useSession } from "../../session"
import type { AdminUser, PageOf } from "../../types"
import { manyResultText } from "./manyResult"
import ReasonModal from "./ReasonModal"

const PAGE_SIZE = 10

export default function UsersTab() {
  const { user: me } = useSession()
  const { message } = AntApp.useApp()

  const [search, setSearch] = useState("")
  const [role, setRoleFilter] = useState<string | null>(null)
  const [status, setStatus] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [data, setData] = useState<PageOf<AdminUser> | null>(null)
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<number[]>([])
  const [banTarget, setBanTarget] = useState<AdminUser | "selected" | null>(null) // who the ban pop-up is for

  const filters = { search, role, status }

  const load = useCallback(() => {
    setLoading(true)
    adminUsers({ search, role, status, page, size: PAGE_SIZE })
      .then((answer) => {
        setData(answer)
        setSelected([])
      })
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [search, role, status, page, message])
  useEffect(load, [load])

  async function attempt(action: () => Promise<unknown>, done: string) {
    try {
      await action()
      message.success(done)
      load()
    } catch (err) {
      message.error((err as Error).message) // e.g. "Admins can't be banned"
    }
  }

  async function ban(reason: string) {
    const target = banTarget
    setBanTarget(null)
    if (target === "selected") {
      try {
        message.info(manyResultText(await banMany(selected, reason), "banned"), 6)
        load()
      } catch (err) {
        message.error((err as Error).message)
      }
    } else if (target) {
      await attempt(() => banUser(target.id, reason), `${target.name} is banned and logged out`)
    }
  }

  async function unbanSelected() {
    try {
      message.info(manyResultText(await unbanMany(selected), "unbanned"), 6)
      load()
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  return (
    <>
      <div className="admin-filters">
        <Input.Search
          placeholder="Search name or email"
          allowClear
          onSearch={(value) => {
            setPage(1)
            setSearch(value.trim())
          }}
          style={{ maxWidth: 280 }}
        />
        <Select
          allowClear
          placeholder="Any role"
          style={{ width: 130 }}
          value={role}
          onChange={(value) => {
            setPage(1)
            setRoleFilter(value ?? null)
          }}
          options={[
            { value: "user", label: "Users" },
            { value: "admin", label: "Admins" },
          ]}
        />
        <Select
          allowClear
          placeholder="Any status"
          style={{ width: 140 }}
          value={status}
          onChange={(value) => {
            setPage(1)
            setStatus(value ?? null)
          }}
          options={[
            { value: "active", label: "Active" },
            { value: "banned", label: "Banned" },
          ]}
        />
        <Button icon={<DownloadOutlined />} onClick={() => exportCsv("users", filters).catch((err) => message.error(err.message))}>
          Export CSV
        </Button>
      </div>

      <Space wrap style={{ marginBottom: 12 }}>
        <span className="muted">{selected.length} selected</span>
        <Button danger disabled={!selected.length} onClick={() => setBanTarget("selected")}>
          Ban selected
        </Button>
        <Button disabled={!selected.length} onClick={unbanSelected}>
          Unban selected
        </Button>
      </Space>

      <Table
        rowKey="id"
        loading={loading}
        dataSource={data?.items ?? []}
        scroll={{ x: true }}
        locale={{ emptyText: "No users match these filters" }}
        rowSelection={{ selectedRowKeys: selected, onChange: (keys) => setSelected(keys as number[]) }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        columns={[
          { title: "Name", render: (u: AdminUser) => <Link to={`/admin/users/${u.id}`}>{u.name}</Link> },
          { title: "Email", dataIndex: "email" },
          {
            title: "Role",
            render: (u: AdminUser) => (
              <Select
                size="small"
                value={u.role}
                disabled={u.id === me?.id} // you can't change your own role (the server refuses too)
                options={[{ value: "user" }, { value: "admin" }]}
                onChange={(newRole) => attempt(() => setRole(u.id, newRole), `${u.name} is now ${newRole}`)}
              />
            ),
          },
          {
            title: "Status",
            render: (u: AdminUser) => (u.banned ? <Tag color="red" title={u.ban_reason ?? ""}>banned</Tag> : <Tag color="green">active</Tag>),
          },
          { title: "Joined", render: (u: AdminUser) => when(u.joined_at) },
          {
            title: "",
            render: (u: AdminUser) =>
              u.banned ? (
                <Button size="small" onClick={() => attempt(() => unbanUser(u.id), `${u.name} is unbanned`)}>
                  Unban
                </Button>
              ) : u.role === "user" ? ( // admins can't be banned (the server refuses too)
                <Button size="small" danger onClick={() => setBanTarget(u)}>
                  Ban
                </Button>
              ) : null,
          },
        ]}
      />

      <ReasonModal
        open={banTarget !== null}
        title={banTarget === "selected" ? `Ban ${selected.length} selected user(s)?` : `Ban ${banTarget?.name}?`}
        onCancel={() => setBanTarget(null)}
        onOk={ban}
      />
    </>
  )
}
