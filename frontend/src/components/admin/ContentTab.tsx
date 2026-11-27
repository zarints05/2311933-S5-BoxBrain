// Admin -> Content: every box and every household, with filters, deleting one or many, and CSV.

import { DownloadOutlined } from "@ant-design/icons"
import { App as AntApp, Button, Input, Popconfirm, Segmented, Select, Space, Table, Tag } from "antd"
import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router"
import { adminBoxes, adminHouseholds, deleteBoxes, deleteHouseholds, exportCsv } from "../../api"
import { when } from "../../helpers"
import type { AdminBox, AdminHousehold, PageOf } from "../../types"
import { manyResultText } from "./manyResult"

const PAGE_SIZE = 10

function BoxesList() {
  const { message } = AntApp.useApp()
  const [search, setSearch] = useState("")
  const [shared, setShared] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [data, setData] = useState<PageOf<AdminBox> | null>(null)
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<string[]>([])

  const load = useCallback(() => {
    setLoading(true)
    adminBoxes({ search, shared, page, size: PAGE_SIZE })
      .then((answer) => {
        setData(answer)
        setSelected([])
      })
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [search, shared, page, message])
  useEffect(load, [load])

  async function remove(ids: string[]) {
    try {
      message.success(manyResultText(await deleteBoxes(ids), "box(es) deleted"))
      load()
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  return (
    <>
      <div className="admin-filters">
        <Input.Search
          placeholder="Search label, place or contents"
          allowClear
          onSearch={(value) => {
            setPage(1)
            setSearch(value.trim())
          }}
          style={{ maxWidth: 300 }}
        />
        <Select
          allowClear
          placeholder="Personal and shared"
          style={{ width: 190 }}
          value={shared}
          onChange={(value) => {
            setPage(1)
            setShared(value ?? null)
          }}
          options={[
            { value: "no", label: "Personal boxes" },
            { value: "yes", label: "In a household" },
          ]}
        />
        <Button icon={<DownloadOutlined />} onClick={() => exportCsv("boxes", { search, shared }).catch((err) => message.error(err.message))}>
          Export CSV
        </Button>
      </div>

      <Space style={{ marginBottom: 12 }}>
        <span className="muted">{selected.length} selected</span>
        <Popconfirm title={`Delete ${selected.length} box(es)?`} okText="Delete" okButtonProps={{ danger: true }} onConfirm={() => remove(selected)} disabled={!selected.length}>
          <Button danger disabled={!selected.length}>Delete selected</Button>
        </Popconfirm>
      </Space>

      <Table
        rowKey="id"
        loading={loading}
        dataSource={data?.items ?? []}
        scroll={{ x: true }}
        locale={{ emptyText: "No boxes match these filters" }}
        rowSelection={{ selectedRowKeys: selected, onChange: (keys) => setSelected(keys as string[]) }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        columns={[
          { title: "No.", dataIndex: "number", width: 70 },
          { title: "Label", render: (b: AdminBox) => <Link to={`/boxes/${b.id}`}>{b.label}</Link> },
          { title: "Place", dataIndex: "location" },
          { title: "Owner", render: (b: AdminBox) => <Link to={`/admin/users/${b.owner_id}`}>{b.owner_email}</Link> },
          { title: "Household", render: (b: AdminBox) => (b.household_name ? <Tag color="purple">{b.household_name}</Tag> : "-") },
          { title: "Added", render: (b: AdminBox) => when(b.created_at) },
          {
            title: "",
            render: (b: AdminBox) => (
              <Popconfirm title={`Delete box ${b.number}?`} okText="Delete" okButtonProps={{ danger: true }} onConfirm={() => remove([b.id])}>
                <Button size="small" danger>Delete</Button>
              </Popconfirm>
            ),
          },
        ]}
      />
    </>
  )
}

function HouseholdsList() {
  const { message } = AntApp.useApp()
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(1)
  const [data, setData] = useState<PageOf<AdminHousehold> | null>(null)
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<number[]>([])

  const load = useCallback(() => {
    setLoading(true)
    adminHouseholds({ search, page, size: PAGE_SIZE })
      .then((answer) => {
        setData(answer)
        setSelected([])
      })
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [search, page, message])
  useEffect(load, [load])

  async function remove(ids: number[]) {
    try {
      message.success(manyResultText(await deleteHouseholds(ids), "household(s) deleted"))
      load()
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  return (
    <>
      <div className="admin-filters">
        <Input.Search
          placeholder="Search household name"
          allowClear
          onSearch={(value) => {
            setPage(1)
            setSearch(value.trim())
          }}
          style={{ maxWidth: 280 }}
        />
      </div>

      <Space style={{ marginBottom: 12 }}>
        <span className="muted">{selected.length} selected</span>
        <Popconfirm title={`Delete ${selected.length} household(s)? Their boxes are kept.`} okText="Delete" okButtonProps={{ danger: true }} onConfirm={() => remove(selected)} disabled={!selected.length}>
          <Button danger disabled={!selected.length}>Delete selected</Button>
        </Popconfirm>
      </Space>

      <Table
        rowKey="id"
        loading={loading}
        dataSource={data?.items ?? []}
        scroll={{ x: true }}
        locale={{ emptyText: "No households match this search" }}
        rowSelection={{ selectedRowKeys: selected, onChange: (keys) => setSelected(keys as number[]) }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        columns={[
          { title: "Name", render: (h: AdminHousehold) => <Link to={`/households/${h.id}`}>{h.name}</Link> },
          { title: "Owner", render: (h: AdminHousehold) => <Link to={`/admin/users/${h.owner_id}`}>{h.owner_email}</Link> },
          { title: "People", dataIndex: "members", width: 90 },
          { title: "Boxes", dataIndex: "boxes", width: 90 },
          { title: "Started", render: (h: AdminHousehold) => when(h.created_at) },
          {
            title: "",
            render: (h: AdminHousehold) => (
              <Popconfirm title={`Delete ${h.name}? Its boxes are kept.`} okText="Delete" okButtonProps={{ danger: true }} onConfirm={() => remove([h.id])}>
                <Button size="small" danger>Delete</Button>
              </Popconfirm>
            ),
          },
        ]}
      />
    </>
  )
}

export default function ContentTab() {
  const [list, setList] = useState<"boxes" | "households">("boxes")
  return (
    <>
      <Segmented
        style={{ marginBottom: 16 }}
        value={list}
        onChange={(value) => setList(value as "boxes" | "households")}
        options={[
          { value: "boxes", label: "Boxes" },
          { value: "households", label: "Households" },
        ]}
      />
      {list === "boxes" ? <BoxesList /> : <HouseholdsList />}
    </>
  )
}
