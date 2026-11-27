// Sign up (/signup). Everyone starts with the role "user".

import { Alert, Button, Form, Input } from "antd"
import { useState } from "react"
import { Link, Navigate } from "react-router"
import { useSession } from "../session"

export default function SignupPage() {
  const { user, register } = useSession()
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function submit(values: { name: string; email: string; password: string }) {
    setBusy(true)
    setError("")
    try {
      await register(values.name, values.email, values.password)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="panel auth-card">
      <h1 className="auth-title">Sign up</h1>
      <p className="auth-text">Make an account to keep track of your boxes.</p>
      {error && <Alert type="error" title={error} showIcon style={{ marginBottom: 16 }} />}
      <Form layout="vertical" onFinish={submit}>
        <Form.Item name="name" label="Name" rules={[{ required: true, whitespace: true }]}>
          <Input />
        </Form.Item>
        <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}>
          <Input autoComplete="email" />
        </Form.Item>
        <Form.Item
          name="password"
          label="Password"
          extra="At least 8 characters, with a letter and a number."
          rules={[
            { required: true, min: 8 },
            { pattern: /(?=.*[A-Za-z])(?=.*\d)/, message: "Needs a letter and a number" },
          ]}
        >
          <Input.Password autoComplete="new-password" />
        </Form.Item>
        <Button type="primary" htmlType="submit" loading={busy} block>
          Create account
        </Button>
      </Form>
      <p className="auth-switch">
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </div>
  )
}
