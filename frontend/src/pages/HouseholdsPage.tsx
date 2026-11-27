// Households (/households): the ones I'm in, and a form to start a new one.

import { App as AntApp, Button, Empty, Input, List, Space, Tag } from "antd"
import { useEffect, useState } from "react"
import { Link } from "react-router"
import { createHousehold, myHouseholds } from "../api"
import PageTitle from "../components/PageTitle"
import type { Household } from "../types"

export default function HouseholdsPage() {
  const { message } = AntApp.useApp()
  const [households, setHouseholds] = useState<Household[]>([])
  const [loading, setLoading] = useState(true)
  const [name, setName] = useState("")

  useEffect(() => {
    myHouseholds()
      .then(setHouseholds)
      .catch((err) => message.error(err.message))
      .finally(() => setLoading(false))
  }, [message])

  async function create() {
    try {
      const household = await createHousehold(name)
      setHouseholds([...households, household])
      setName("")
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  return (
    <>
      <PageTitle title="Households" text="Share boxes with your family or flatmates. The owner decides what each person may do." />
      <div className="panel" style={{ marginBottom: 20 }}>
        <h3>My households</h3>
        <List
          loading={loading}
          dataSource={households}
          locale={{ emptyText: <Empty description="You are not in a household yet" /> }}
          renderItem={(h) => (
            <List.Item>
              <Link to={`/households/${h.id}`}>{h.name}</Link>
              <span>
                {h.members.length} people · I may:{" "}
                {h.my_rights.map((right) => (
                  <Tag key={right}>{right}</Tag>
                ))}
              </span>
            </List.Item>
          )}
        />
      </div>

      <div className="panel">
        <h3>Start a household</h3>
        <Space.Compact style={{ width: "100%" }}>
          <Input placeholder="e.g. Our flat" value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
          <Button type="primary" disabled={!name.trim()} onClick={create}>
            Create
          </Button>
        </Space.Compact>
      </div>
    </>
  )
}
