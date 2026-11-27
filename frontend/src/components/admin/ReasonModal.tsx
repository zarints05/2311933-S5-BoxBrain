// The pop-up that asks why someone is being banned. OK stays greyed out until a reason is typed,
// because the server refuses an empty reason too.

import { Input, Modal } from "antd"
import { useState } from "react"

type ReasonModalProps = {
  open: boolean
  title: string
  onCancel: () => void
  onOk: (reason: string) => void
}

export default function ReasonModal({ open, title, onCancel, onOk }: ReasonModalProps) {
  const [reason, setReason] = useState("")

  return (
    <Modal
      open={open}
      title={title}
      okText="Ban"
      okButtonProps={{ danger: true, disabled: !reason.trim() }}
      onCancel={onCancel}
      onOk={() => onOk(reason.trim())}
      afterClose={() => setReason("")}
      destroyOnHidden
    >
      <Input.TextArea
        autoFocus
        rows={3}
        maxLength={300}
        placeholder="Reason (the user sees it when they are thrown out)"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
      />
    </Modal>
  )
}
