# Shortli

**Turn long URLs into short, shareable urls in seconds.**

Live: [shortli.fastapicloud.dev](https://shortli.fastapicloud.dev)

Shortli is a full-stack URL shortener. Create short urls with custom aliases, expiry dates, and QR codes. Manage them from a dashboard. Share them anywhere. Admins get product-wide stats, charts, and exports.

## Features

**For users**

- Sign up and log in. Passwords hashed with Argon2. JWT sessions, rate-limited login. Change your password anytime from the account menu.
- No account needed for a quick link: the landing page form shortens a url as a guest. Guest links expire after 24 hours and cannot use custom aliases.
- Create short urls: 6-character generated code or your own custom alias.
- Optional title and expiry date per url.
- Smart preview: paste a URL and get its title, description, tags, reachability status, and alias suggestions automatically.
- Broken urls blocked before creation. The destination is probed first.
- No duplicates: shortening the same URL twice returns the existing url.
- Dashboard: search, filter by type and expiry, paginate. Copy, share, delete, or generate a QR code (PNG download included) for any url.
- Export your urls as CSV, JSON, or PDF.

**For admins**

- Stats tiles: users, urls, aliases, expiring and expired urls, deletions, new activity in the last 7 and 14 days.
- Charts for creation, expiry, and deletion trends. Top users and recent activity lists.
- Full exports: CSV, JSON, and branded PDF. Password hashes are never exported.

**Under the hood**

- Redirects served from Redis cache when configured, database otherwise. 307 redirect, 404 for unknown, deleted, or expired codes.
- Expired urls purge hourly and on read. Deleted and expired urls are snapshotted to audit tables before removal. Nothing disappears silently.
- SSRF protection on every outbound fetch: public IPs only, redirect hops revalidated, timeouts and size caps enforced.
- Ownership checks on every url. Another user's url returns 404, not 403.
- Single deployment: FastAPI serves the built frontend and the API from one origin.

## Stack

| Layer    | Technology                                               |
| -------- | -------------------------------------------------------- |
| Frontend | React 19, Vite, Tailwind CSS v4, shadcn/ui, React Router |
| Backend  | FastAPI, SQLModel, Pydantic                              |
| Database | PostgreSQL in production, SQLite locally                 |
| Cache    | Redis (optional, fail-open)                              |
| Auth     | Argon2 password hashing, JWT, SlowAPI rate limiting      |
| Tests    | pytest (backend), k6 (load tests)                        |

## Quick start

**Prerequisites:** Python 3.12+, Node.js 20+, `uv`

Works with zero infrastructure: SQLite locally, Redis skipped if unset.

### 1. Backend

```bash
cd backend
uv sync
```

Create `backend/.env`:

```ini
JWT_SECRET=<random string, at least 32 bytes>
```

Optional:

```ini
DATABASE_URL=postgresql://user:pass@localhost:5432/shortli
REDIS_URL=redis://localhost:6379/0
ADMIN_USERNAME=your_username
CORS_ORIGINS=http://localhost:5173
```

```bash
uv run fastapi dev main.py   # http://localhost:8000
```

Local Postgres only, if you want it:

```bash
cd backend && docker compose up -d   # needs DB_NAME / DB_USERNAME / DB_PASSWORD in backend/.env
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

The frontend talks to `http://localhost:8000` by default. Override with `VITE_API_URL` in `frontend/.env` if needed.

### 3. Production build

```bash
cd frontend && npm run build
```

Vite writes the build to `backend/dist/`. FastAPI serves it, so production is one process and one origin: `https://shortli.fastapicloud.dev/{short_code}` resolves every short url.

## API

Base path: `/api/v1`. Authenticated routes need `Authorization: Bearer <token>`.

| Endpoint                                    | Access               | Purpose                                             |
| ------------------------------------------- | -------------------- | --------------------------------------------------- |
| `POST /auth/register`                       | Public               | Create account                                      |
| `POST /auth/login`                          | Public, rate-limited | Log in, get JWT                                     |
| `GET /auth/me`                              | Authenticated        | Current user                                        |
| `POST /auth/change-password`                | Authenticated, rate-limited | Change password (verifies current password) |
| `DELETE /auth/me`                           | Authenticated        | Delete account (snapshots all urls first)           |
| `POST /urls/preview`                        | Public, rate-limited | Title, description, tags, reachability, alias ideas |
| `POST /urls`                                | Optional auth        | Create url, or return the existing one. Guests: rate-limited, 24-hour expiry, no custom alias |
| `GET /urls?q=&kind=&expiry=&limit=&offset=` | Authenticated        | Search, filter, paginate your urls                  |
| `GET /urls/export-data?format=csv\|json`    | Authenticated        | Export your urls                                    |
| `DELETE /urls/{short_code}`                 | Owner                | Delete url (snapshotted first)                      |
| `GET /admin/stats`                          | Admin                | Stats, charts, top users, recent lists              |
| `GET /admin/export-data`                    | Admin                | Export users, urls, deletions, expirations          |
| `GET /health`                               | Public               | `{"status":"ok"}`                                   |
| `GET /{short_code}`                         | Public               | Redirect to the long URL (307)                      |

Full feature inventory: [FEATURES.md](FEATURES.md).

## Configuration

| Variable               | Required | Default                         | Purpose                                      |
| ---------------------- | -------- | ------------------------------- | -------------------------------------------- |
| `JWT_SECRET`           | Yes      | -                               | Signing secret, min. 32 bytes                |
| `DATABASE_URL`         | No       | SQLite file                     | PostgreSQL in production                     |
| `REDIS_URL`            | No       | Off                             | Redirect cache and shared rate-limit storage |
| `ADMIN_USERNAME`       | No       | -                               | Comma-separated admin usernames              |
| `CORS_ORIGINS`         | No       | `localhost:5173,localhost:3000` | Allowed frontend origins                     |
| `ACCESS_TOKEN_MINUTES` | No       | `30`                            | JWT lifetime                                 |
| `LOG_LEVEL`            | No       | `INFO`                          | Backend stdout log level (`DEBUG`…`CRITICAL`) |
| `VITE_API_URL`         | No       | `http://localhost:8000`         | Frontend API base URL                        |

## Project structure

```
backend/        FastAPI app: main.py, models.py, routers/, seed.py, tests/
frontend/       React SPA: src/pages/, src/components/, src/lib/
load-tests/     k6 scenarios against production (see load-tests/README.md)
FEATURES.md     Complete feature inventory
```

## Development

```bash
# Backend tests
cd backend && uv run pytest

# Seed fake data (users, urls, deletions, expirations)
cd backend && uv run python seed.py --users 10 --urls 5 --list

# Frontend lint and build
cd frontend && npm run lint && npm run build
```

## Design decisions worth knowing

- **No migration step.** Tables, including the deleted, expired, and deleted-user audit snapshots, are created from SQLModel metadata on startup.
- **Admins are config, not a role column.** `ADMIN_USERNAME` decides access. No schema change needed to promote an account.
- **PDF exports run in the browser** (jsPDF, lazy-loaded) so the initial bundle stays lean.
- **Redis is optional.** If it is down, redirects fall back to the database. Caching never blocks a request.

## Known limitations

Shortli deliberately does not ship click analytics, url editing after creation, password reset, email verification, API keys, custom domains, or bulk actions. The full list is in [FEATURES.md](FEATURES.md).
