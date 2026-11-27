// My profile (/profile): change name, change password, see and end my sign-ins.

import { App as AntApp, Button, Form, Input, Table, Tag } from "antd"
import { useEffect, useState } from "react"
import { changeName, changePassword, endSignIn, mySignIns } from "../api"
import PageTitle from "../components/PageTitle"
import { useSession } from "../session"
import type { SignIn } from "../types"

export default function ProfilePage() {
  const { user, setUser } = useSession()
  const { message } = AntApp.useApp()
  const [signIns, setSignIns] = useState<SignIn[]>([])
  const [passwordForm] = Form.useForm()

  const loadSignIns = () => mySignIns().then(setSignIns).catch((err) => message.error(err.message))
  useEffect(() => {
    loadSignIns()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (!user) return null

  return (
    <>
      <PageTitle title="My profile" text={`${user.email} · ${user.role}`} />
      <div className="panel" style={{ marginBottom: 20 }}>
        <h3>My details</h3>
        <Form
          layout="inline"
          initialValues={{ name: user.name }}
          onFinish={async ({ name }) => {
            try {
              setUser(await changeName(name))
              message.success("Name saved")
            } catch (err) {
              message.error((err as Error).message)
            }
          }}
        >
          <Form.Item name="name" rules={[{ required: true, whitespace: true }]}>
            <Input />
          </Form.Item>
          <Button htmlType="submit" type="primary">Save name</Button>
        </Form>
      </div>

      <div className="panel" style={{ marginBottom: 20 }}>
        <h3>Change password</h3>
        <Form
          form={passwordForm}
          layout="vertical"
          style={{ maxWidth: 360 }}
          onFinish={async ({ old_password, new_password }) => {
            try {
              await changePassword(old_password, new_password)
              passwordForm.resetFields()
              message.success("Password changed. Your other devices were logged out.")
              loadSignIns()
            } catch (err) {
              message.error((err as Error).message)
            }
          }}
        >
          <Form.Item name="old_password" label="Old password" rules={[{ required: true }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item
            name="new_password"
            label="New password"
            rules={[{ required: true, min: 8 }, { pattern: /(?=.*[A-Za-z])(?=.*\d)/, message: "Needs a letter and a number" }]}
          >
            <Input.Password />
          </Form.Item>
          <Button htmlType="submit" type="primary">Change password</Button>
        </Form>
      </div>

      <div className="panel">
        <h3>Where I'm logged in</h3>
        <Table
          rowKey="id"
          dataSource={signIns}
          pagination={false}
          scroll={{ x: true }}
          columns={[
            { title: "Browser", render: (s: SignIn) => <>{s.browser} {s.this_device && <Tag color="blue">this device</Tag>}</> },
            { title: "IP", dataIndex: "ip" },
            { title: "Since", render: (s: SignIn) => new Date(s.started_at).toLocaleString() },
            {
              title: "",
              render: (s: SignIn) =>
                !s.this_device && (
                  <Button size="small" danger onClick={async () => { await endSignIn(s.id); loadSignIns() }}>
                    Log out
                  </Button>
                ),
            },
          ]}
        />
      </div>
    </>
  )
}
