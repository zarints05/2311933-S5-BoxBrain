# BoxBrain: Final Project Report

| | |
|---|---|
| **Course** | CSE309, Autumn 2026 |
| **Student** | Zarin Tasnim (2311933) |
| **Project** | BoxBrain, a shared inventory of what is inside every box at home |
| **Repository** | https://github.com/zarints05/2311933-S5-BoxBrain |
| **Report date** | 28 November 2026 |

This report covers the finished project: what it is for (Part A), the exact requirements (Part B), how it is built (Part C), screenshots of the live app (Part D), and how the work was done (Part E). The planning documents from the mid-term are still in `docs/01-prd.md`, `docs/02-srs.md` and `docs/03-tdd.md`.

---

## 1. Executive summary

### 1.1 Project overview

BoxBrain remembers what is inside every storage box and where the box is kept. Each box gets a number, a label, a place, a list of contents and the date it was last opened. Instead of opening box after box, you search for the thing you need and BoxBrain tells you which box it is in and where that box is.

Boxes are private to the person who added them. A family or a group of flatmates can share boxes in a **household**, where the owner decides what each member may do: add boxes, edit them, or choose who looks after a box (its keeper).

The frontend is **React + TypeScript** (Vite, Ant Design). The backend is **FastAPI + SQLModel**. Data is stored in **Supabase PostgreSQL**, and both parts run on **Vercel**.

### 1.2 What was built since the mid-term

At the mid-term, BoxBrain was a single-user app: anyone who opened it could see and change every box. For the final version I added:

- **Accounts:** sign up, log in, log out, change name, change password, and a list of devices where you are logged in.
- **JWT authentication:** a 15-minute access token and a refresh token that is stored on the server only as a SHA-256 hash and rotates on every use.
- **Password security:** bcrypt with a server-side pepper, and a 15-minute lock after five wrong passwords in a row.
- **RBAC:** two roles (`user`, `admin`) stored in the database and one permission module, `backend/app/permissions.py`, used by every route.
- **Ownership:** every box belongs to the person who added it. Other people's boxes answer `404`.
- **Households:** shared boxes with per-member switches (`can_add`, `can_edit`, `can_assign`). Only the owner can rename, delete or manage members.
- **Admin dashboard:** statistics, user management with bans, roles and bulk actions, a page per user, content moderation, an activity log, a security view and CSV exports.
- **Tests:** 16 pytest tests for login, token rejection, RBAC rules and the admin features.

### 1.3 Live links

| What | Link |
|---|---|
| Frontend | https://2311933-s5-project-name.vercel.app |
| API | https://2311933-s5-project-name.vercel.app/api/v1 |
| API docs | https://2311933-s5-project-name.vercel.app/api/docs |
| Repository | https://github.com/zarints05/2311933-S5-BoxBrain |

---

## Part A. Product requirements (PRD)

### A1. Problem

Things stored in boxes get lost in plain sight. People remember putting something away but not which box it went into, so they open several boxes every time. In a shared home it is worse, because nobody knows what the others packed or who last moved a box.

### A2. Users and roles

| Who | What they need |
|---|---|
| **Box owner** (role `user`) | Record their boxes, search them, keep them private |
| **Household owner** (role `user`) | Share boxes with family or flatmates and decide what each person may do |
| **Household member** (role `user`) | See the shared boxes and do what the owner allowed |
| **Admin** (role `admin`) | Look after accounts and content: ban abusers, remove bad content, read the activity log |

### A3. Goals

1. Find which box holds an item in a few seconds with search.
2. Keep each person's boxes private unless they share them.
3. Let a household share boxes with different permissions for each member.
4. Give admins the tools to manage users and content safely.
5. Run online with real security: hashed passwords, short-lived tokens, server-side permission checks.

### A4. Scope

**In scope:** accounts, boxes with search and "not opened for a year", households with per-member switches, keepers, the admin dashboard, the activity log, CSV exports, Vercel deployment.

**Out of scope for this course:** QR labels, photos of box contents, rooms inside locations, moving mode, email verification and password reset by email.

### A5. User stories

| # | As a… | I want to… | So that… |
|---|---|---|---|
| U1 | visitor | sign up with my email and a password | I can keep my own boxes |
| U2 | user | log in and stay logged in on this device | I don't type my password all the time |
| U3 | user | add, edit and delete my boxes | my list stays correct |
| U4 | user | search labels, places and contents | I find the right box quickly |
| U5 | user | see where I'm logged in and log a device out | I stay in control of my account |
| U6 | user | change my name and password | my account stays up to date and safe |
| U7 | household owner | invite people and choose what each one may do | sharing doesn't mean losing control |
| U8 | household member | add or edit shared boxes if allowed | the household list stays complete |
| U9 | household member with "assign" | choose who looks after a box | everyone knows who to ask |
| U10 | admin | search users and ban one or many with a reason | abusers are stopped at once |
| U11 | admin | delete any box or household | bad content can be removed |
| U12 | admin | read the activity log and the security view | I can see what happened and spot attacks |
| U13 | admin | export users, boxes and activity as CSV | I can keep records outside the app |

---

## Part B. Software requirements (SRS)

### B1. Introduction

This part lists what BoxBrain must do. Every requirement has an ID, and section B7 shows where each one is implemented and tested.

### B2. Functional requirements

**Accounts and tokens**

| ID | Requirement |
|---|---|
| FR-1 | A visitor can sign up with name, email and password. The email is stored in lowercase and must be unique (`409` if taken). |
| FR-2 | Passwords need at least 8 characters with a letter and a number. They are stored only as a bcrypt hash of the password mixed with a secret pepper. |
| FR-3 | Login returns an access token (JWT, 15 minutes, holding the user id, role and sign-in id) and a refresh token (7 days). |
| FR-4 | Every protected route checks the access token. Missing, fake, changed or expired tokens get `401`. |
| FR-5 | The refresh token works once: refreshing returns a new pair and the old refresh token stops working. |
| FR-6 | Logout ends the sign-in on the server. Its access token and refresh token stop working at once. |
| FR-7 | A user can list their open sign-ins (browser, IP, times) and end any of them. |
| FR-8 | A user can change their name, and change their password if they give the current one. A wrong current password is refused (`400`) and logged. Changing the password ends every other sign-in. |
| FR-9 | Five wrong passwords in a row lock the account for 15 minutes (`429`). |
| FR-10 | The frontend refreshes the tokens once when a request gets `401`, logs out if that fails, and shows a spinner (not the logged-out page) while the login is restored. |

**Boxes and households**

| ID | Requirement |
|---|---|
| FR-11 | A user can add, read, edit and delete their own boxes. Box numbers are unique per person, and "last opened" can't be in the future. |
| FR-12 | A user sees only their own boxes and the boxes of households they belong to. Any other box answers `404`. |
| FR-13 | Any user can start a household and becomes its owner. |
| FR-14 | The owner can add members by email and switch `can_add`, `can_edit` and `can_assign` for each one. |
| FR-15 | Members may add boxes (`can_add`), edit household boxes (`can_edit`) and choose a keeper (`can_assign`) only when switched on. Otherwise `403`. |
| FR-16 | Only the owner may rename or delete the household, add or remove members and change switches. A member may leave by themselves. |

**Admin**

| ID | Requirement |
|---|---|
| FR-17 | Statistics: users, admins, banned users, boxes, households, new in the last 7 days, failed logins in 24 hours, open sign-ins. |
| FR-18 | Users list with search, role and status filters and pages; a page per user with their boxes, households, sign-ins and recent activity. |
| FR-19 | Ban (with a reason) and unban, one or many at once. A ban ends all of the user's sign-ins, and the user is refused on their next request. |
| FR-20 | Change a user's role, and log a user out on every device. |
| FR-21 | An admin can't change their own role and can't ban an admin. |
| FR-22 | List every box and household with filters, and delete one or many. |
| FR-23 | Activity log of sign-ups, logins, failed logins, logouts, profile and password changes, role changes, bans, deletes and exports, each with the user, IP address, browser and time, with filters and search. |
| FR-24 | Security view: failed logins grouped by IP and by account, and the accounts locked right now. |
| FR-25 | CSV exports of users, boxes and activity that use the filters on screen. Every export is logged. |

### B3. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Input is validated with Pydantic. Bad input gets `422` with the field name. |
| NFR-2 | Errors have one shape, `{"detail": "..."}`. Unexpected errors get `500` with a short message and never a stack trace. |
| NFR-3 | No secrets in the repository. They come from environment variables; the repo has only `.env.example`. |
| NFR-4 | CORS allows only the deployed frontend. |
| NFR-5 | The app works on phones and computers, with loading, error and empty states. |
| NFR-6 | Data is kept in a hosted database (Supabase), not in a temporary file. |

### B4. Roles and permission matrix

**Roles** (`ROLE_RIGHTS` in `permissions.py`):

| Right | user | admin |
|---|:---:|:---:|
| `add_boxes` | ✓ | ✓ |
| `make_households` | ✓ | ✓ |
| `open_dashboard` | | ✓ |
| `manage_users` | | ✓ |
| `moderate` | | ✓ |
| `read_log` | | ✓ |
| `export` | | ✓ |

**One box** (`box_rights()`):

| Who | view | edit | delete | assign keeper |
|---|:---:|:---:|:---:|:---:|
| The person who added it | ✓ | ✓ | ✓ | |
| Admin | ✓ | ✓ | ✓ | |
| Household owner (household box) | ✓ | ✓ | ✓ | ✓ |
| Member with `can_edit` | ✓ | ✓ | | |
| Member with `can_assign` | ✓ | | | ✓ |
| Any other member | ✓ | | | |
| Anyone else | `404` | | | |

**One household** (`household_rights()`): the owner has add, edit, assign and manage. A member has exactly the switches that are on. Manage (rename, delete, members) is never given to a member.

### B5. Use cases

**UC-1: Log in.** The user enters email and password. The server checks the lock, the bcrypt hash and the ban, then creates a sign-in row and two tokens. The browser keeps them and shows the home page. Wrong password: `401`. Fifth wrong password: `429`. Banned: `403` with the reason.

**UC-2: Edit a shared box.** A member opens a household box and presses Edit. The server checks the access token, finds the box, works out the member's rights with `box_rights()`, and saves only if "edit" is there. Otherwise `403` "You may not edit this box".

**UC-3: Ban a user.** An admin opens Users, presses Ban and types a reason. The server checks `manage_users`, refuses if the target is an admin, saves the ban, ends all of the target's sign-ins and logs it. On the banned user's next click, `guards.py` answers `403` and the page logs them out with the reason.

### B6. Acceptance criteria

1. A token with one changed character, an expired token or no token gets `401` on `/api/v1/me`.
2. A refresh token used twice fails the second time.
3. User A gets `404` on user B's box.
4. A member without `can_edit` gets `403` when editing a household box; a member with it gets `200`.
5. Only the owner can rename or delete a household.
6. A normal user gets `403` on every `/api/v1/admin` route.
7. An admin can't change their own role or ban another admin.
8. A banned user is refused on the very next request.
9. An export holds the same rows as the filtered table and appears in the activity log.

### B7. Traceability

| Requirement | Code | Test |
|---|---|---|
| FR-1, FR-2 | `accounts/schemas.py`, `accounts/security.py`, `AccountService.register` | `test_login_with_right_and_wrong_password` |
| FR-3, FR-4 | `accounts/security.py`, `accounts/guards.py` | `test_no_token_and_fake_token_get_401`, `test_expired_token_gets_401`, `test_changed_token_gets_401` |
| FR-5, FR-6 | `AccountService.refresh`, `AccountService.logout` | `test_refresh_token_works_only_once_and_logout_ends_the_session` |
| FR-8 | `AccountService.change_password` | `test_wrong_old_password_is_refused_and_logged` |
| FR-9 | `AccountService.login` | `test_lockout_after_five_wrong_passwords` |
| FR-11, FR-12 | `boxes/service.py`, `permissions.box_rights` | `test_users_cannot_see_each_others_boxes` |
| FR-14 to FR-16 | `households/service.py`, `permissions.household_rights` | `test_household_switches_and_owner_only_actions` |
| FR-18 | `AdminService.users`, `AdminService.user_detail` | `test_user_filters_and_detail` |
| FR-19, FR-21 | `AdminService.ban`, `ban_many`, `change_role` | `test_admin_safety_rules_and_ban`, `test_bulk_ban_skips_admins_and_unban_works` |
| FR-20 | `AdminService.end_sign_ins` | `test_admin_can_end_a_users_sign_ins` |
| FR-22 | `AdminService.delete_boxes`, `delete_households` | `test_moderation_deletes_boxes_and_households` |
| FR-24, FR-25 | `AdminService.security`, `AdminService.export` | `test_security_view_and_csv_export` |
| RBAC on admin routes | `admin/router.py`, `permissions.needs` | `test_normal_user_cannot_use_admin_routes` |

---

## Part C. Technical design (TDD)

### C1. Technology stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 19, TypeScript, Vite, Ant Design 6, React Router | Required stack; Ant Design gives tables, forms and pop-ups |
| Backend | FastAPI, SQLModel | Required stack; `Depends` makes the permission checks reusable |
| Auth | PyJWT (HS256), bcrypt | Small, well-known libraries |
| Database | Supabase PostgreSQL (transaction pooler) | Hosted, free, works with serverless functions |
| Tests | pytest with FastAPI's TestClient | Runs against a temporary SQLite file |
| Hosting | Vercel | One project for the frontend and the FastAPI backend |

### C2. System architecture

```mermaid
flowchart LR
    B["Browser<br/>React app"] -- "/ (pages)" --> F["Vercel<br/>frontend"]
    B -- "/api/v1/... + Bearer token" --> A["Vercel<br/>FastAPI"]
    A --> G["guards.py<br/>who is calling?"]
    G --> P["permissions.py<br/>may they?"]
    P --> S["service.py<br/>rules"]
    S --> R["repository.py<br/>queries"]
    R --> D[("Supabase<br/>PostgreSQL")]
```

`vercel.json` sends `/api/...` to the backend and everything else to the frontend, so the app and the API share one address.

### C3. Backend and frontend structure

The backend has one folder per feature (`accounts`, `boxes`, `households`, `events`, `admin`). Each uses classes in three layers: a **router** with the URLs, a **service** class with the rules (`AccountService`, `BoxService`, `HouseholdService`, `AdminService`), and a **repository** class with the queries (`AccountRepository`, `BoxRepository`, `HouseholdRepository`, `AdminRepository`). Shared pieces sit at the top of `app/`: `config.py`, `database.py`, `clock.py` and `permissions.py`.

The frontend keeps every server call in `api.ts`, the login state in `session.tsx`, the routes and guards in `App.tsx`, one file per page in `pages/`, and the admin tabs in `components/admin/`.

### C4. Data model

```mermaid
erDiagram
    users ||--o{ sign_ins : "logs in on"
    users ||--o{ boxes : "adds"
    users ||--o{ households : "owns"
    households ||--o{ household_members : "has"
    users ||--o{ household_members : "is"
    households ||--o{ boxes : "shares"
    users ||--o{ events : "does"
```

| Table | Main columns |
|---|---|
| `users` | id, name, email (unique), password_hash, role, banned, ban_reason, failed_logins, locked_until, joined_at |
| `sign_ins` | id, user_id, refresh_hash (SHA-256, unique), ip, browser, started_at, last_used_at, expires_at, ended_at |
| `boxes` | id (UUID), number, label, location, contents, notes, last_opened_on, owner_id, household_id, keeper_id, created_at, updated_at |
| `households` | id, name, owner_id, created_at |
| `household_members` | id, household_id, user_id, can_add, can_edit, can_assign |
| `events` | id, kind, user_id, email, note, ip, browser, at |

### C5. API design

All routes start with `/api/v1`. The full list is in the README and at `/api/docs`. Lists that can grow (admin users, boxes, households, events) take `page` and `size` (at most 100) and answer `{items, total, page, size}`. Errors always look like `{"detail": "..."}`. Status codes: `200`/`201`/`204` success, `400` broken rule, `401` not logged in, `403` not allowed or banned, `404` not found or not visible, `409` conflict, `422` bad input, `429` locked.

### C6. JWT authentication design

**Created.** After sign-up or login, `AccountService.start_sign_in()` makes a random refresh token (`secrets.token_urlsafe(32)`), saves a `sign_ins` row holding its SHA-256 hash, and calls `new_access_token(user_id, role, sign_in_id)` in `accounts/security.py`. That signs `{sub, role, sid, exp}` with `TOKEN_SECRET` using HS256, valid for at most 15 minutes.

**Verified.** Every protected route depends on `who_is_calling()` in `accounts/guards.py`. It reads the Bearer token, decodes it with `read_access_token()` (HS256 only; `sub`, `sid` and `exp` required), loads the user from the database, refuses a banned user with `403`, and checks the sign-in in `sid` hasn't ended. The role used for permissions comes from the database, not from the token.

**Refreshed.** When a request gets `401`, `api.ts` posts the refresh token to `/api/v1/auth/refresh`. The server finds the sign-in by the token's hash, checks it and the user, then **rotates**: a new refresh token replaces the old hash. Two requests that fail together share one refresh call, so the second one doesn't use a token that was just replaced.

**Revoked.** Logout, "log out this device", a password change (other devices), an admin's "log out everywhere" and a ban all set `ended_at` on the sign-in. Because the access token carries `sid`, it stops working on the next request even before it expires.

**Expired.** After 15 minutes PyJWT raises `ExpiredSignatureError`; the guard answers `401 "Token expired"` and the frontend refreshes as above.

The tokens are kept in the browser's localStorage. That is simpler than a cookie but readable by any script on the page, so the access token is short-lived, the refresh token is useless after one use, and every sign-in can be ended from the server.

### C7. RBAC design

All rules are in `backend/app/permissions.py`:

- **Roles:** `Right` names each right, `ROLE_RIGHTS` maps roles to rights, and `needs(right)` is a dependency factory. A route writes `Depends(needs(Right.ADD_BOXES))`. It runs `current_user` first (`401`/`403` banned) and then checks the right (`403`).
- **Households:** `household_rights(household, user, member)` gives the owner everything and a member only their switches.
- **Boxes:** `box_rights(box, user, rights_in_household, in_household)` combines ownership, the admin role and household rights into view, edit, delete and assign. The service calls `must(rights, "edit", message)` before changing anything.

The server sends the result back to the browser (`rights` on every box, `my_rights` on every household), so the buttons match the server. The admin router has a router-level `needs(Right.OPEN_DASHBOARD)` and each route asks for its own right as well.

### C8. Admin dashboard design

`/admin` has four number tiles, a line of extra numbers, and four tabs whose name is kept in the URL (`?tab=activity`): **Users**, **Boxes and households**, **Activity log** and **Security**. A user's name opens `/admin/users/{id}`. Tables are paged on the server. Bulk actions answer `{done, skipped}`, so one refusal (for example an admin in a bulk ban) doesn't stop the rest. The `*_query()` methods in `AdminRepository` are shared by the lists and the CSV exports, which is why an export always matches the table.

### C9. Security design and threats

| Threat | What stops it |
|---|---|
| Stolen database | bcrypt hashes with a pepper that isn't in the database; refresh tokens stored only as hashes |
| Guessing passwords | 5 wrong passwords lock the account for 15 minutes; failures are logged and shown in the security view |
| Finding out which emails exist | Unknown email and wrong password give the same message |
| Changed or fake token | HS256 signature check with `TOKEN_SECRET`; only HS256 accepted |
| Stolen access token | Lives 15 minutes; dies at once on logout or ban through `sid` |
| Stolen refresh token | Rotation: it works only once; every sign-in can be ended |
| Using someone else's box | Ownership check, answered with `404` so the box can't even be found |
| Hidden buttons used anyway | Every rule is checked on the server |
| Admin abuse | Admins can't change their own role or ban another admin; everything is logged |
| Leaking internals | Generic `500` message; the password hash is never sent; no secrets in the repo |
| Other websites calling the API | CORS allows only `ALLOWED_ORIGINS` |

### C10. Deployment on Vercel

One Vercel project, built from the `main` branch, with two services set in `vercel.json`. The environment variables are `DATABASE_URL` (Supabase transaction pooler, port 6543), `TOKEN_SECRET`, `PASSWORD_PEPPER` and `ALLOWED_ORIGINS`. The backend uses `NullPool` and turns off prepared statements because the transaction pooler doesn't support them. On the first request, `build_tables()` creates any missing tables. The first two admins were made by changing `role` in Supabase's table editor.

### C11. Testing

`backend/tests/` holds 16 pytest tests that run against a temporary SQLite database:

- **Login and tokens:** right and wrong password, lockout, no token, fake token, changed token, expired token, refresh rotation, logout.
- **RBAC:** other people's boxes, admin routes for normal users, household switches and owner-only actions, admin safety rules and the ban, moderation by a normal user.
- **Admin:** filters and user detail, bulk ban with skipped admins, ending a user's sign-ins, moderation, security view, CSV export with filters, logging of failed password changes and exports.

Run them with `cd backend` and `python -m pytest`.

---

## Part D. Evidence: screenshots of the live app

_(Add screenshots from the live Vercel site.)_

### D1. User side
- Log in page with the demo accounts
- Home page with boxes, search and the number tiles
- Household page: members and their switches
- Profile: change password and sign-ins

### D2. Security behaviour
- A request denied by RBAC (adder@ editing a Flat 4B box: `403`)
- An expired token rejected (`401 Token expired` in the Network tab, followed by the refresh)
- A banned user thrown out with the reason

### D3. Admin dashboard
- Numbers and the users table with filters
- A user's page
- Boxes and households with bulk delete
- Activity log
- Security view
- A downloaded CSV file

### D4. Deployment
- Vercel project with the environment variable names (values hidden)
- `/api/docs` on the live URL

### D5. Tests
- `python -m pytest` with 16 passed

---

## Part E. Project management and conclusion

### E1. How to run and test

See "Running it on your computer" in the README. In short: `pip install -r requirements-dev.txt` and `fastapi dev main.py` in `backend`, `npm install` and `npm run dev` in `frontend`, and `python -m pytest` in `backend` for the tests.

### E2. GitHub work

Each piece of work started as a GitHub issue, was done on a branch named `Zarin/#<issue>-<title>`, and was merged into `main` through a pull request with `Closes #<issue>`. The final features were done under issue #7.

### E3. Limitations

- Tokens are kept in localStorage instead of an httpOnly cookie (see C6 for how the risk is reduced).
- Boxes from the mid-term version were stored without an owner, so they don't appear in the new version.
- No email verification or "forgot password" by email.
- The lockout is per account; there is no separate limit per IP address.

### E4. Future work

- QR labels that open a box's page, photos of what's inside, and rooms inside places.
- An httpOnly refresh cookie.
- Email verification and password reset.
- A history of who opened or moved each box.

### E5. Sources, libraries and tools

FastAPI, SQLModel, Pydantic, PyJWT, bcrypt, psycopg, React, React Router, Ant Design, Vite, pytest, Supabase and Vercel, each used through its official documentation. The report follows the structure of the course's sample report.

_(Note how AI tools were used, following the course rules.)_
