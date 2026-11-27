// One household (/households/3): members and their switches.
// Only the owner ("manage") can change switches, add or remove people, rename or delete.

import { App as AntApp, Button, Checkbox, Input, Popconfirm, Result, Space, Spin, Switch, Table, Tag } from "antd"
import { useEffect, useState } from "react"
import { useNavigate, useParams } from "react-router"
import { addMember, changeMember, deleteHousehold, fetchHousehold, removeMember, renameHousehold, type Switches } from "../api"
import PageTitle from "../components/PageTitle"
import { useSession } from "../session"
import type { Household, Member } from "../types"

const SWITCHES: { key: keyof Switches; label: string }[] = [
  { key: "can_add", label: "Add boxes" },
  { key: "can_edit", label: "Edit boxes" },
  { key: "can_assign", label: "Choose keeper" },
]

export default function HouseholdPage() {
  const id = Number(useParams().id)
  const { user } = useSession()
  const { message } = AntApp.useApp()
  const navigate = useNavigate()

  const [household, setHousehold] = useState<Household | null>(null)
  const [error, setError] = useState("")
  const [email, setEmail] = useState("")
  const [newSwitches, setNewSwitches] = useState<Switches>({ can_add: true, can_edit: false, can_assign: false })
  const [newName, setNewName] = useState("")

  useEffect(() => {
    fetchHousehold(id)
      .then(setHousehold)
      .catch((err) => setError(err.message))
  }, [id])

  // Run an action and show its error (e.g. 403 from the server) if it fails
  async function attempt(action: () => Promise<void>, done: string) {
    try {
      await action()
      message.success(done)
    } catch (err) {
      message.error((err as Error).message)
    }
  }

  if (error) return <Result status="404" title={error} />
  if (!household) return <Spin />

  const isOwner = household.my_rights.includes("manage")

  const columns = [
    { title: "Name", render: (m: Member) => <>{m.name} {m.is_owner && <Tag color="gold">owner</Tag>}</> },
    { title: "Email", dataIndex: "email" },
    ...SWITCHES.map((s) => ({
      title: s.label,
      render: (m: Member) => (
        <Switch
          size="small"
          checked={m[s.key]}
          disabled={!isOwner || m.is_owner}
          onChange={(on) =>
            attempt(async () => {
              const switches = { can_add: m.can_add, can_edit: m.can_edit, can_assign: m.can_assign, [s.key]: on }
              setHousehold(await changeMember(id, m.user_id, switches))
            }, "Saved")
          }
        />
      ),
    })),
    {
      title: "",
      render: (m: Member) =>
        !m.is_owner && (isOwner || m.user_id === user?.id) ? (
          <Button
            size="small"
            danger
            onClick={() =>
              attempt(async () => {
                await removeMember(id, m.user_id)
                if (m.user_id === user?.id) navigate("/households")
                else setHousehold(await fetchHousehold(id))
              }, "Removed")
            }
          >
            {m.user_id === user?.id ? "Leave" : "Remove"}
          </Button>
        ) : null,
    },
  ]

  return (
    <>
      <PageTitle
        title={household.name}
        text={`I may: ${household.my_rights.join(", ")}`}
        action={
          isOwner && (
            <Popconfirm title="Delete this household?" onConfirm={() => attempt(async () => { await deleteHousehold(id); navigate("/households") }, "Deleted")}>
              <Button danger>Delete household</Button>
            </Popconfirm>
          )
        }
      />

      <div className="panel" style={{ marginBottom: 20 }}>
        <h3>Members</h3>
        <Table rowKey="user_id" columns={columns} dataSource={household.members} pagination={false} scroll={{ x: true }} />
      </div>

      {isOwner && (
        <div className="panel">
          <h3>Owner tools</h3>
          <Space direction="vertical" style={{ width: "100%" }}>
            <Space wrap>
              <Input placeholder="Email of the person to add" value={email} onChange={(e) => setEmail(e.target.value)} style={{ width: 260 }} />
              {SWITCHES.map((s) => (
                <Checkbox key={s.key} checked={newSwitches[s.key]} onChange={(e) => setNewSwitches({ ...newSwitches, [s.key]: e.target.checked })}>
                  {s.label}
                </Checkbox>
              ))}
              <Button type="primary" onClick={() => attempt(async () => { setHousehold(await addMember(id, email, newSwitches)); setEmail("") }, "Member added")}>
                Add
              </Button>
            </Space>
            <Space.Compact style={{ maxWidth: 420 }}>
              <Input placeholder="New name" value={newName} onChange={(e) => setNewName(e.target.value)} />
              <Button disabled={!newName.trim()} onClick={() => attempt(async () => setHousehold(await renameHousehold(id, newName)), "Renamed")}>
                Rename
              </Button>
            </Space.Compact>
          </Space>
        </div>
      )}
    </>
  )
}
