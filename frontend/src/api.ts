// Every call to the BoxBrain backend is in this file.
//
// Logging in gives two tokens, kept in localStorage:
//   access token  - sent with every request ("Authorization: Bearer ..."), dies after 15 minutes
//   refresh token - only used to get a new pair when the access token has died
// If a request answers 401, we refresh ONCE and try again. If that fails too, we log out.

import type {
  AdminBox,
  AdminHousehold,
  AdminStats,
  AdminUser,
  AdminUserDetail,
  Box,
  BoxInput,
  EventRow,
  Household,
  ManyResult,
  PageOf,
  SecurityView,
  SignIn,
  User,
} from "./types"

type Tokens = { access_token: string; refresh_token: string; user: User }

const STORE = "boxbrain_tokens"

function readTokens(): Tokens | null {
  try {
    const text = localStorage.getItem(STORE)
    return text ? JSON.parse(text) : null
  } catch {
    return null
  }
}

function keepTokens(tokens: Tokens | null) {
  try {
    if (tokens) localStorage.setItem(STORE, JSON.stringify(tokens))
    else localStorage.removeItem(STORE)
  } catch {
    // storage blocked: the user will just have to log in again next time
  }
}

// The session code (session.tsx) sets this, so we can tell it when we had to log out
let onLoggedOut = () => {}
export function whenLoggedOut(callback: () => void) {
  onLoggedOut = callback
}

// FastAPI sends { "detail": "text" } or { "detail": [ {loc, msg}, ... ] }
async function errorText(response: Response): Promise<string> {
  try {
    const data = await response.json()
    if (typeof data.detail === "string") return data.detail
    if (Array.isArray(data.detail)) {
      return data.detail.map((p: { loc: string[]; msg: string }) => `${p.loc[p.loc.length - 1]}: ${p.msg}`).join(", ")
    }
  } catch {
    // not JSON
  }
  return `Something went wrong (error ${response.status})`
}

function send(url: string, method: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = { "Content-Type": "application/json" }
  const tokens = readTokens()
  if (tokens) headers.Authorization = `Bearer ${tokens.access_token}`
  return fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
}

// Swap the refresh token for a new pair. Two requests that fail together share one refresh.
let refreshing: Promise<boolean> | null = null
export function refreshTokens(): Promise<boolean> {
  if (!refreshing) {
    refreshing = (async () => {
      const tokens = readTokens()
      if (!tokens) return false
      const response = await fetch("/api/v1/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: tokens.refresh_token }),
      })
      if (!response.ok) {
        keepTokens(null)
        return false
      }
      keepTokens(await response.json())
      return true
    })().finally(() => {
      refreshing = null
    })
  }
  return refreshing
}

// Sends a request with the access token and deals with the answers every page cares about:
// 401 -> refresh once and try again (or log out), 403 "banned" -> log out at once.
async function sendLoggedIn(url: string, method = "GET", body?: unknown): Promise<Response> {
  let response = await send(url, method, body)
  if (response.status === 401 && readTokens()) {
    if (await refreshTokens()) {
      response = await send(url, method, body) // try again with the new token
    } else {
      onLoggedOut()
    }
  }
  if (response.status === 403) {
    const text = await errorText(response.clone())
    if (text.startsWith("This account is banned")) {
      keepTokens(null)
      onLoggedOut()
    }
    throw new Error(text)
  }
  if (!response.ok) throw new Error(await errorText(response))
  return response
}

async function call(url: string, method = "GET", body?: unknown) {
  const response = await sendLoggedIn(url, method, body)
  return response.status === 204 ? null : response.json()
}

// "?search=a&role=admin", leaving out empty filters
export function query(params: Record<string, string | number | null | undefined>): string {
  const parts = Object.entries(params)
    .filter(([, value]) => value !== null && value !== undefined && value !== "")
    .map(([key, value]) => `${key}=${encodeURIComponent(String(value))}`)
  return parts.length ? `?${parts.join("&")}` : ""
}

// A plain link can't send the Authorization header, so we fetch the file and save it ourselves
export async function downloadCsv(url: string, fileName: string) {
  const response = await sendLoggedIn(url)
  const link = document.createElement("a")
  link.href = URL.createObjectURL(await response.blob())
  link.download = fileName
  link.click()
  URL.revokeObjectURL(link.href)
}

// ---------- accounts ----------

async function getTokens(url: string, body: unknown): Promise<User> {
  const response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
  if (!response.ok) throw new Error(await errorText(response))
  const tokens: Tokens = await response.json()
  keepTokens(tokens)
  return tokens.user
}

export const register = (name: string, email: string, password: string) => getTokens("/api/v1/auth/register", { name, email, password })
export const login = (email: string, password: string) => getTokens("/api/v1/auth/login", { email, password })

export async function logout() {
  const tokens = readTokens()
  keepTokens(null)
  if (tokens) await fetch("/api/v1/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: tokens.refresh_token }) })
}

// When the page opens: do we still have a working login?
export async function restoreLogin(): Promise<User | null> {
  if (!readTokens()) return null
  if (!(await refreshTokens())) return null
  return readTokens()?.user ?? null
}

export const changeName = (name: string): Promise<User> => call("/api/v1/me", "PATCH", { name })
export const changePassword = (old_password: string, new_password: string) => call("/api/v1/me/password", "POST", { old_password, new_password })
export const mySignIns = (): Promise<SignIn[]> => call("/api/v1/me/sign-ins")
export const endSignIn = (id: number) => call(`/api/v1/me/sign-ins/${id}`, "DELETE")

// ---------- boxes ----------

export const fetchBoxes = (): Promise<Box[]> => call("/api/v1/boxes")
export const fetchBox = (id: string): Promise<Box> => call(`/api/v1/boxes/${id}`)
export const addBox = (input: BoxInput): Promise<Box> => call("/api/v1/boxes", "POST", input)
export const changeBox = (id: string, changes: Partial<BoxInput>): Promise<Box> => call(`/api/v1/boxes/${id}`, "PATCH", changes)
export const setKeeper = (id: string, keeper_id: number | null): Promise<Box> => call(`/api/v1/boxes/${id}/keeper`, "PUT", { keeper_id })
export const deleteBox = (id: string) => call(`/api/v1/boxes/${id}`, "DELETE")

// ---------- households ----------

export type Switches = { can_add: boolean; can_edit: boolean; can_assign: boolean }

export const myHouseholds = (): Promise<Household[]> => call("/api/v1/households")
export const fetchHousehold = (id: number): Promise<Household> => call(`/api/v1/households/${id}`)
export const createHousehold = (name: string): Promise<Household> => call("/api/v1/households", "POST", { name })
export const renameHousehold = (id: number, name: string): Promise<Household> => call(`/api/v1/households/${id}`, "PATCH", { name })
export const deleteHousehold = (id: number) => call(`/api/v1/households/${id}`, "DELETE")
export const addMember = (id: number, email: string, switches: Switches): Promise<Household> =>
  call(`/api/v1/households/${id}/members`, "POST", { email, ...switches })
export const changeMember = (id: number, userId: number, switches: Switches): Promise<Household> =>
  call(`/api/v1/households/${id}/members/${userId}`, "PATCH", switches)
export const removeMember = (id: number, userId: number) => call(`/api/v1/households/${id}/members/${userId}`, "DELETE")

// ---------- admin ----------

type Filters = Record<string, string | number | null | undefined>
const ADMIN = "/api/v1/admin"

export const adminStats = (): Promise<AdminStats> => call(`${ADMIN}/stats`)

export const adminUsers = (filters: Filters): Promise<PageOf<AdminUser>> => call(`${ADMIN}/users${query(filters)}`)
export const adminUser = (id: number): Promise<AdminUserDetail> => call(`${ADMIN}/users/${id}`)
export const banUser = (id: number, reason: string) => call(`${ADMIN}/users/${id}/ban`, "POST", { reason })
export const unbanUser = (id: number) => call(`${ADMIN}/users/${id}/unban`, "POST")
export const setRole = (id: number, role: string) => call(`${ADMIN}/users/${id}/role`, "PUT", { role })
export const signOutUser = (id: number): Promise<{ ended: number }> => call(`${ADMIN}/users/${id}/sign-out`, "POST")
export const banMany = (ids: number[], reason: string): Promise<ManyResult> => call(`${ADMIN}/users/ban-many`, "POST", { ids, reason })
export const unbanMany = (ids: number[]): Promise<ManyResult> => call(`${ADMIN}/users/unban-many`, "POST", { ids })

export const adminBoxes = (filters: Filters): Promise<PageOf<AdminBox>> => call(`${ADMIN}/boxes${query(filters)}`)
export const deleteBoxes = (ids: string[]): Promise<ManyResult> => call(`${ADMIN}/boxes/delete`, "POST", { ids })
export const adminHouseholds = (filters: Filters): Promise<PageOf<AdminHousehold>> => call(`${ADMIN}/households${query(filters)}`)
export const deleteHouseholds = (ids: number[]): Promise<ManyResult> => call(`${ADMIN}/households/delete`, "POST", { ids })

export const adminEvents = (filters: Filters): Promise<PageOf<EventRow>> => call(`${ADMIN}/events${query(filters)}`)
export const adminSecurity = (days: number): Promise<SecurityView> => call(`${ADMIN}/security?days=${days}`)

// what: "users", "boxes" or "events". The filters are the ones on screen, so the file matches the table.
export const exportCsv = (what: string, filters: Filters) => downloadCsv(`${ADMIN}/export/${what}.csv${query(filters)}`, `${what}.csv`)
