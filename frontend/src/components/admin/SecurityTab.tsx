// Admin -> Security: failed logins grouped by IP address and by account, and the accounts locked right now.

import { App as AntApp, Empty, Select, Table, Tag } from "antd"
import { useEffect, useState } from "react"
import { adminSecurity } from "../../api"
import { when } from "../../helpers"
import type { SecurityView } from "../../types"

export default function SecurityTab() {
  const { message } = AntApp.useApp()
  const [days, setDays] = useState(7)
  const [view, setView] = useState<SecurityView | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    adminSecurity(days)
      .then(setView)
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [days, message])

  return (
    <>
      <div className="admin-filters">
        <span className="muted">Failed logins in the last</span>
        <Select
          value={days}
          style={{ width: 120 }}
          onChange={setDays}
          options={[
            { value: 1, label: "24 hours" },
            { value: 7, label: "7 days" },
            { value: 30, label: "30 days" },
          ]}
        />
      </div>

      <div className="admin-two">
        <div>
          <h3>By IP address</h3>
          <Table
            rowKey="ip"
            size="small"
            loading={loading}
            pagination={false}
            dataSource={view?.by_ip ?? []}
            locale={{ emptyText: "No failed logins" }}
            columns={[
              { title: "IP", dataIndex: "ip" },
              { title: "Fails", render: (r: { fails: number }) => <Tag color={r.fails >= 5 ? "red" : "default"}>{r.fails}</Tag> },
              { title: "Last try", render: (r: { last: string }) => when(r.last) },
            ]}
          />
        </div>
        <div>
          <h3>By account</h3>
          <Table
            rowKey={(r) => r.email ?? "unknown"}
            size="small"
            loading={loading}
            pagination={false}
            dataSource={view?.by_account ?? []}
            locale={{ emptyText: "No failed logins" }}
            columns={[
              { title: "Email", render: (r: { email: string | null }) => r.email ?? "-" },
              { title: "Fails", render: (r: { fails: number }) => <Tag color={r.fails >= 5 ? "red" : "default"}>{r.fails}</Tag> },
              { title: "Last try", render: (r: { last: string }) => when(r.last) },
            ]}
          />
        </div>
      </div>

      <h3 style={{ marginTop: 24 }}>Locked right now</h3>
      {view && view.locked.length === 0 ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No account is locked (5 wrong passwords lock one for 15 minutes)" />
      ) : (
        <Table
          rowKey="id"
          size="small"
          pagination={false}
          dataSource={view?.locked ?? []}
          columns={[
            { title: "Email", dataIndex: "email" },
            { title: "Locked until", render: (r: { locked_until: string }) => when(r.locked_until) },
          ]}
        />
      )}
    </>
  )
}
