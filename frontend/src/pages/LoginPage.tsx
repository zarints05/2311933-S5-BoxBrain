// Log in (/login), with the demo accounts for the instructor beside the form.

import { Alert, Button, Form, Input } from "antd"
import { useState } from "react"
import { Link, Navigate } from "react-router"
import { useSession } from "../session"

// Demo accounts only (no real person's password). They must also exist: sign them up on the
// site, then make the two admins admin in Supabase (users table -> role). Edit this list to change them.
const DEMO_ACCOUNTS = [
  { role: "Admin", email: "admin1@boxbrain-demo.com", password: "BoxAdmin1" },
  { role: "Admin", email: "admin2@boxbrain-demo.com", password: "BoxAdmin2" },
  { role: "Owner", email: "owner@boxbrain-demo.com", password: "BoxUser1" },
  { role: "Member", email: "helper@boxbrain-demo.com", password: "BoxUser2" },
  { role: "Member", email: "adder@boxbrain-demo.com", password: "BoxUser3" },
]

type LoginValues = { email: string; password: string }

export default function LoginPage() {
  const { user, logIn } = useSession()
  const [form] = Form.useForm<LoginValues>()
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function submit(values: LoginValues) {
    setBusy(true)
    setError("")
    try {
      await logIn(values.email, values.password)
    } catch (err) {
      setError((err as Error).message) // "Wrong email or password", "Too many wrong passwords...", banned...
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-row">
      <div className="panel auth-card">
        <h1 className="auth-title">Log in</h1>
        <p className="auth-text">Welcome back to BoxBrain.</p>
        {error && <Alert type="error" title={error} showIcon style={{ marginBottom: 16 }} />}
        <Form form={form} layout="vertical" onFinish={submit}>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}>
            <Input autoComplete="email" />
          </Form.Item>
          <Form.Item name="password" label="Password" rules={[{ required: true }]}>
            <Input.Password autoComplete="current-password" />
          </Form.Item>
          <Button type="primary" htmlType="submit" loading={busy} block>
            Log in
          </Button>
        </Form>
        <p className="auth-switch">
          No account? <Link to="/signup">Sign up</Link>
        </p>
      </div>

      <div className="panel demo-card">
        <h3>Demo accounts</h3>
        <p className="muted">Copy one into the form, or press Use.</p>
        {DEMO_ACCOUNTS.map((account) => (
          <div key={account.email} className="demo-row">
            <span className={`demo-role ${account.role === "Admin" ? "admin" : ""}`}>{account.role}</span>
            <span className="demo-login">
              <span>{account.email}</span>
              <span className="muted">{account.password}</span>
            </span>
            <Button size="small" onClick={() => form.setFieldsValue({ email: account.email, password: account.password })}>
              Use
            </Button>
          </div>
        ))}
      </div>
    </div>
  )
}
