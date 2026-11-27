// The shape of the data the backend sends and receives.

// One box, exactly as the backend sends it
export type Box = {
  id: string
  number: number
  label: string
  location: string
  contents: string // one item per line
  notes: string | null
  last_opened_on: string // "2026-11-06"
  owner_id: number
  household_id: number | null
  keeper_id: number | null
  rights: string[] // what I may do with it: "view", "edit", "delete", "assign"
  created_at: string
  updated_at: string
}

// What we send when we add a box (and, partly, when we change one)
export type BoxInput = {
  number: number
  label: string
  location: string
  contents: string
  notes: string | null
  last_opened_on: string
  household_id?: number | null // only when adding a box
}

// GET /api/v1/boxes answers with a page of boxes
export type BoxPage = {
  items: Box[]
  total: number // all boxes in the database, not only this page
  offset: number
  limit: number
}

// The logged-in person (backend: accounts/schemas.py UserOut)
export type User = {
  id: number
  name: string
  email: string
  role: "user" | "admin"
  joined_at: string
}

export type Member = {
  user_id: number
  name: string
  email: string
  is_owner: boolean
  can_add: boolean
  can_edit: boolean
  can_assign: boolean
}

export type Household = {
  id: number
  name: string
  owner_id: number
  my_rights: string[] // "add", "edit", "assign", "manage"
  members: Member[]
}

export type SignIn = {
  id: number
  ip: string
  browser: string
  started_at: string
  last_used_at: string
  this_device: boolean
}

// ---------- Admin (backend: admin/service.py) ----------

export type PageOf<T> = { items: T[]; total: number; page: number; size: number }

export type ManyResult = { done: (number | string)[]; skipped: { id: number | string; reason: string }[] }

export type AdminStats = {
  users: number
  admins: number
  banned: number
  boxes: number
  households: number
  new_users_7d: number
  new_boxes_7d: number
  new_households_7d: number
  failed_logins_24h: number
  open_sign_ins: number
}

export type AdminUser = {
  id: number
  name: string
  email: string
  role: "user" | "admin"
  banned: boolean
  ban_reason: string | null
  failed_logins: number
  locked_until: string | null
  joined_at: string
}

export type EventRow = {
  id: number
  kind: string
  user_id: number | null
  email: string | null
  note: string
  ip: string
  browser: string
  at: string
}

export type AdminUserDetail = {
  user: AdminUser
  boxes: Box[]
  households: { id: number; name: string; is_owner: boolean }[]
  sign_ins: Omit<SignIn, "this_device">[]
  events: EventRow[]
}

export type AdminBox = Box & { owner_email: string | null; household_name: string | null; created_at: string }

export type AdminHousehold = {
  id: number
  name: string
  owner_id: number
  owner_email: string | null
  members: number
  boxes: number
  created_at: string
}

export type SecurityView = {
  days: number
  by_ip: { ip: string; fails: number; last: string }[]
  by_account: { email: string | null; fails: number; last: string }[]
  locked: { id: number; email: string; locked_until: string }[]
}

// Every kind of event in the activity log (backend: events/log.py EVENT_KINDS)
export const EVENT_KINDS = [
  "signup",
  "login",
  "login_failed",
  "logout",
  "profile_changed",
  "password_changed",
  "password_change_failed",
  "sign_in_ended",
  "role_changed",
  "banned",
  "unbanned",
  "box_deleted",
  "household_deleted",
  "exported",
]
