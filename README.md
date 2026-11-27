# BoxBrain

I keep a lot of things in boxes: winter clothes, old documents, kitchen extras. Every time I need something, I end up opening five boxes to find it. BoxBrain fixes that. You give every box a number, write down what is inside and where the box is kept, and then you search for the thing ("passport") instead of digging through boxes. Families and flatmates can share their boxes in a household, and each person gets their own permissions.

This is my course project for CSE309 (Zarin Tasnim, 2311933). The backend is FastAPI, the frontend is React with TypeScript and Ant Design, and it runs on Vercel with a Supabase database.

**Status:** final version `1.0.0`.

| | |
|---|---|
| Live site | https://2311933-s5-project-name.vercel.app |
| API docs | https://2311933-s5-project-name.vercel.app/api/docs |
| Final report | [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md) |

## Test accounts for the instructor

The log in page lists these accounts with their demo passwords, and there is a "Use" button beside each one. The passwords are also in the submission form and the report PDF.

| User ID (email) | Role | In the household "Flat 4B" |
|---|---|---|
| admin1@boxbrain-demo.com | admin | no |
| admin2@boxbrain-demo.com | admin | no |
| owner@boxbrain-demo.com | user | **owner** |
| helper@boxbrain-demo.com | user | member: add, edit, assign |
| adder@boxbrain-demo.com | user | member: add only |

**The shared household:** "Flat 4B", owned by owner@. helper@ may add boxes, edit the household's boxes and choose a keeper for them. adder@ may only add boxes.

Things to try:

- Log in as **adder@** and open a Flat 4B box that isn't theirs. There is no Edit button, and the server answers `403` anyway. Opening `/admin` shows "Admins only".
- Log in as **helper@** and open the same box. They can edit it and pick a keeper.
- Log in as **owner@** and open Flat 4B. They can switch each member's permissions, add members, rename the household or delete it.
- Log in as **admin1@** and open Admin: ban adder@ with a reason (they are thrown out on their next click), then look at the activity log, the security tab and the CSV exports. admin1@ can't change their own role and can't ban admin2@.

**How the admins were made:** everyone signs up as a normal `user`. There is no way to become an admin through the app. The first admins were made by changing the `role` column of their row in the Supabase `users` table to `admin`. After that, an admin can change other people's roles in the dashboard.

## What it can do

**Everyone with an account:**

- Add a box with its number, a label, where it is kept, what is inside (one thing per line), notes and the day it was last opened
- See their boxes as cards, search labels, places and contents, and find boxes nobody has opened for a year
- Edit or delete **only their own** boxes; other people's boxes don't exist for them (`404`)
- Change their name and password, see where they are logged in, and log out any of those devices
- Start a household and decide what each member may do

**Household members**, depending on the switches the owner turned on:

- `add`: add boxes to the household
- `edit`: edit the household's boxes
- `assign`: choose which member looks after a box (the keeper)

Only the owner may rename or delete the household and manage its members.

**Admins** get a dashboard with:

- **Numbers:** users, admins, banned users, boxes and households, what is new in the last 7 days, failed logins and open sign-ins
- **Users:** search, role and status filters, pages, ban and unban with a reason (one or many at once), change role, and a page per user with their boxes, households, sign-ins and recent activity, plus "log out everywhere"
- **Boxes and households:** every box and household with filters, delete one or many
- **Activity log:** sign-ups, logins, failed logins, logouts, password changes, role changes, bans, deletes and exports, with the user, IP address, browser and time, plus filters and search
- **Security:** failed logins by IP address and by account, and the accounts locked right now
- **CSV exports** of users, boxes and activity, using the filters on screen

## Security in short

- Passwords are mixed with a secret **pepper** (HMAC-SHA256) and hashed with **bcrypt**. The pepper lives only in an environment variable, never in the database.
- The **access token** is a JWT signed with `TOKEN_SECRET`. It lasts 15 minutes and holds the user id, role and sign-in id. A missing, changed, fake or expired token gets `401`.
- The **refresh token** is a random string. The server keeps only its SHA-256 hash in the `sign_ins` table, and it **rotates**: each use gives a new one and the old one stops working.
- **Logout**, "log out this device", a password change and a ban all end the sign-in on the server, so the access token stops working on the next request too.
- Every permission rule is in one file, [`backend/app/permissions.py`](backend/app/permissions.py), and the server checks it on every request. The buttons in the page follow the same rules, but hiding a button is not what keeps data safe.
- Five wrong passwords in a row lock the account for 15 minutes.
- Errors never show a stack trace, CORS only allows my own site, and there are no secrets in this repo, only [`.env.example`](.env.example).

## Built with

| Part | What I used |
|---|---|
| Backend | Python, FastAPI, SQLModel, PyJWT, bcrypt |
| Database | Supabase PostgreSQL online, a SQLite file on my laptop |
| Frontend | React, TypeScript, Vite, Ant Design, React Router, my own CSS |
| Tests | pytest |
| Hosting | Vercel (frontend and backend in one project) |

## How a request travels

```
 Browser (React)                         Backend (FastAPI)
 ───────────────                         ─────────────────
 a page calls a function in api.ts
   └─ adds "Authorization: Bearer <access token>"
          │
          ▼
       router.py ── Depends(...) ──▶ who is calling?  (accounts/guards.py)
          │                          may they do it?  (permissions.py)    401 / 403 if not
          ▼
       service.py   ── the rules (owner, household switches, unique numbers, dates)
          ▼
       repository.py ── database queries ──▶ Supabase tables
```

When the access token has expired, the server answers `401`. `api.ts` then swaps the refresh token for a new pair once and repeats the request. If that fails too, the user is logged out.

## API

| Area | Routes |
|---|---|
| Accounts | `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout` |
| My account | `GET/PATCH /api/v1/me`, `POST /api/v1/me/password`, `GET /api/v1/me/sign-ins`, `DELETE /api/v1/me/sign-ins/{id}` |
| Boxes | `GET/POST /api/v1/boxes`, `GET/PATCH/DELETE /api/v1/boxes/{id}`, `PUT /api/v1/boxes/{id}/keeper` |
| Households | `GET/POST /api/v1/households`, `GET/PATCH/DELETE /api/v1/households/{id}`, `POST /api/v1/households/{id}/members`, `PATCH/DELETE /api/v1/households/{id}/members/{user_id}` |
| Admin | `/api/v1/admin/stats`, `/users`, `/users/{id}`, `…/ban`, `…/unban`, `…/role`, `…/sign-out`, `/users/ban-many`, `/users/unban-many`, `/boxes`, `/boxes/delete`, `/households`, `/households/delete`, `/events`, `/security`, `/export/{users,boxes,events}.csv` |

Every route can be tried at `/api/docs`. For the ones that need a login, click **Authorize** and paste an access token.

## Folders

```
backend/
  main.py              starts the app: CORS, error handler, routers, tables
  app/config.py        settings and secrets from environment variables
  app/database.py      the database connection
  app/clock.py         time, IP address and browser helpers
  app/permissions.py   every permission rule: roles, ownership, households
  app/accounts/        sign up, log in, tokens, sign-ins, profile, password
  app/boxes/           boxes
  app/households/      households and their members
  app/events/          the activity log
  app/admin/           the admin dashboard API
  tests/               pytest tests
frontend/src/
  api.ts               every call to the backend, tokens, refresh on 401, CSV downloads
  session.tsx          who is logged in (restored when the page opens)
  App.tsx              colours, top bar and the page for each URL, with the guards
  components/          TopBar, BoxCard, BoxForm, Summary, PageTitle
  components/admin/    the admin tabs: users, content, activity, security
  pages/               Home, Box, Households, Household, Login, Signup, Profile, Admin, Admin user
docs/                  PRD, SRS, TDD and the final report
```

## Running it on your computer

You need Python 3.10 or newer and Node.js 22 or newer. Open two terminals.

**Terminal 1, backend:**

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1        # on Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
fastapi dev main.py
```

**Terminal 2, frontend:**

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. On your computer the data is saved in `backend/boxbrain.db`; delete it to start over. No secrets are needed locally.

**Tests:** `cd backend` then `python -m pytest`. They use a temporary database, never Supabase.

## Putting it online

1. Import the GitHub repo on https://vercel.com/new and deploy (leave Root Directory as `./`).
2. In **Settings → Environment Variables**, add every name from [`.env.example`](.env.example): `DATABASE_URL` (the Supabase Transaction pooler string, port `6543`), `TOKEN_SECRET`, `PASSWORD_PEPPER` and `ALLOWED_ORIGINS` (the Vercel URL). Make each secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
3. Redeploy, because Vercel only reads new variables on a new deployment. The tables are created on the first request.
4. Sign up the test accounts on the live site. To make someone an admin, open Supabase → **Table Editor → users**, change their `role` from `user` to `admin` and save.

## How I work on it

Every change starts as a GitHub issue. I make a branch named `Zarin/#<issue number>-<short title>`, write commits like `feat: add box crud api (#4)`, and open one pull request per issue with `Closes #<issue number>` in the description.

## If something goes wrong

- **PowerShell says running scripts is disabled:** run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- **`fastapi` is not found:** the virtual environment is not active. Activate it first.
- **Sign-up on Vercel says "Something went wrong on the server":** `TOKEN_SECRET` or `PASSWORD_PEPPER` is missing. Add them and redeploy.
- **Logged in, but no Admin link:** the role in Supabase is still `user`, or the page needs a reload after changing it.
- **The Vercel build fails:** open the build logs on Vercel, and check that `npm run build` works inside `frontend/`.
