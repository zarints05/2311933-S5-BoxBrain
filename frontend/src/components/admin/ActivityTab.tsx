// Admin -> Activity log: everything that happened, with who, IP, browser and time.
// Filters: event kind, free text (email, details, IP) and one user (from ?user= in the URL).

import { DownloadOutlined } from "@ant-design/icons"
import { App as AntApp, Button, Input, Select, Table, Tag } from "antd"
import { useEffect, useState } from "react"
import { Link, useSearchParams } from "react-router"
import { adminEvents, exportCsv } from "../../api"
import { when } from "../../helpers"
import { EVENT_KINDS, type EventRow, type PageOf } from "../../types"

const PAGE_SIZE = 15
const RED_KINDS = ["login_failed", "password_change_failed", "banned", "box_deleted", "household_deleted"]

export default function ActivityTab() {
  const { message } = AntApp.useApp()
  const [params, setParams] = useSearchParams()
  const userId = params.get("user") // set by the "All activity" link on a user's page

  const [kind, setKind] = useState<string | null>(null)
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(1)
  const [data, setData] = useState<PageOf<EventRow> | null>(null)
  const [loading, setLoading] = useState(true)

  const filters = { kind, search, user_id: userId }

  useEffect(() => {
    setLoading(true)
    adminEvents({ kind, search, user_id: userId, page, size: PAGE_SIZE })
      .then(setData)
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [kind, search, userId, page, message])

  function clearUser() {
    params.delete("user")
    setParams(params)
    setPage(1)
  }

  return (
    <>
      <div className="admin-filters">
        <Select
          allowClear
          showSearch
          placeholder="Every kind of event"
          style={{ width: 220 }}
          value={kind}
          onChange={(value) => {
            setPage(1)
            setKind(value ?? null)
          }}
          options={EVENT_KINDS.map((k) => ({ value: k, label: k.replace(/_/g, " ") }))}
        />
        <Input.Search
          placeholder="Search email, details or IP"
          allowClear
          onSearch={(value) => {
            setPage(1)
            setSearch(value.trim())
          }}
          style={{ maxWidth: 280 }}
        />
        {userId && (
          <Tag closable onClose={clearUser} color="purple">
            Only user #{userId}
          </Tag>
        )}
        <Button icon={<DownloadOutlined />} onClick={() => exportCsv("events", filters).catch((err) => message.error(err.message))}>
          Export CSV
        </Button>
      </div>

      <Table
        rowKey="id"
        size="small"
        loading={loading}
        dataSource={data?.items ?? []}
        scroll={{ x: true }}
        locale={{ emptyText: "Nothing has happened that matches these filters" }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        columns={[
          { title: "Time", render: (e: EventRow) => <span style={{ whiteSpace: "nowrap" }}>{when(e.at)}</span> },
          { title: "Event", render: (e: EventRow) => <Tag color={RED_KINDS.includes(e.kind) ? "red" : "default"}>{e.kind.replace(/_/g, " ")}</Tag> },
          {
            title: "Who",
            render: (e: EventRow) => (e.user_id ? <Link to={`/admin/users/${e.user_id}`}>{e.email}</Link> : e.email ?? "-"),
          },
          { title: "Details", dataIndex: "note" },
          { title: "IP", dataIndex: "ip" },
          { title: "Browser", dataIndex: "browser" },
        ]}
      />
    </>
  )
}
