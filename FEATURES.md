# Shortli - Complete Feature Inventory

Shortli is a full-stack URL shortener. Authenticated users convert long URLs into short urls, manage those urls from a dashboard, and share them through the application's root domain. Administrators get product-wide statistics, charts, lists, and data exports.

The React single-page application and FastAPI backend are deployed together. In production, canonical short urls use the form:

```text
https://shortli.fastapicloud.dev/{short_code}
```

## 1. Public product experience

### Landing page

- Marketing landing page at `/`.
- Hero example showing a long URL being converted into a short code.
- “How it works” section with three steps.
- Features section describing custom aliases, titles, and expiry dates.
- FAQ accordion.
- Calls to action leading visitors into authentication or the dashboard.
- A quick-shorten form in the hero: paste a long url and get a short link without an account. Guest links expire after 24 hours and cannot use custom aliases or be managed; signed-in visitors create through the same form into their own dashboard. The result offers copy plus a QR code with PNG download, same as the dashboard.

### Health check

- `GET /health` returns `{"status":"ok"}` for deployment and uptime probes.

### Short-url resolution

- Root-level `GET /{short_code}` redirects visitors to the stored long URL with HTTP `307`.
- Redirect targets are cached in Redis when Redis is configured.
- Unknown, deleted, and expired codes return `404`.
- Non-short-code paths, such as SPA deep urls, fall through to the built frontend.
- Static frontend files such as `favicon.ico` are served correctly.

## 2. Authentication and accounts

### Registration and login

- Dedicated `/auth` page with Log in and Sign up modes.
- Mode-specific subtitles:
  - Login: “New to Shortli? Sign up free and start shortening urls.”
  - Signup: “Create your free account to turn long urls into short, shareable urls.”
- Username validation: 3–20 characters.
- Password validation: 8–128 characters.
- Signup requires password confirmation and acceptance of the terms checkbox.
- Password visibility toggles for password and confirmation fields.
- Validation and server errors are displayed in the shared error component.
- Already-authenticated users visiting `/auth` are redirected to `/dashboard`.

### Security and session handling

- Passwords are hashed with Argon2.
- Login returns a JWT access token.
- The frontend stores the token locally and sends it as a Bearer token on authenticated API requests.
- Login attempts are rate-limited per IP.
- Unknown usernames use a dummy password-hash verification path to reduce user-enumeration timing differences.
- Protected dashboard and admin routes require a valid session.

### Account capabilities

- View the current user through `GET /api/v1/auth/me`.
- Change password from the avatar menu's Account submenu (`POST /api/v1/auth/change-password`, rate-limited like login): the current password is verified before the new Argon2 hash is stored. Existing sessions stay valid until their JWT expires. Each password field has an eye toggle to reveal what was typed.
- `is_admin` is included in the current-user response.
- Log out or permanently delete the account from the header account dropdown. Mobile users can also delete the account from the hamburger menu.
- Account deletion is available from the header account dropdown on desktop and from the mobile hamburger menu.
- Deleting an account requires confirmation in an accessible dialog that explains the action is permanent.
- Account deletion snapshots the user's URLs into the deleted-URL audit table and snapshots the account itself into the deleted-user audit table before removing the account, clears the local session, shows an “Account deleted” toast, and returns to the landing page.

## 3. URL creation

### Create form

Authenticated users can create a short url with:

- Long URL — required, validated as an HTTP/HTTPS URL, maximum 2,048 characters.
- Title — optional, trimmed, maximum 100 characters.
- Custom alias — optional, exactly 6 characters using letters, digits, dashes, or underscores.
- Expiry — optional date/time; the UI requires it to be in the future.

Generated codes are 6 characters using letters and digits.

### URL preview and suggestions

When the Long URL field loses focus with a new value, the frontend requests a server-side preview.

The preview provides:

- Suggested title from OpenGraph metadata or the page `<title>`.
- Page description from OpenGraph or meta description.
- Deterministic keyword tags such as `shopping`, `travel`, `docs`, `video`, `social`, `finance`, and `news`.
- Reachability status and HTTP status.
- Up to three custom-alias suggestions.

Behavior details:

- A suggested title fills the Title field only when that field is still empty.
- Description and tags are shown temporarily under the Long URL field.
- Tags and description are not persisted; only the title is saved if submitted through the create form.
- Alias suggestions are clickable chips that fill the Custom alias field.
- Editing the long URL clears stale preview information.

### Broken-URL protection

Before a genuinely new short url is created, the backend probes the destination.

- Network failures, DNS failures, timeouts, and most HTTP error statuses are treated as broken.
- HTTP `401`, `403`, `405`, and `429` are treated as reachable because they commonly indicate bot blocking rather than a dead page.
- Broken destinations are rejected with `422` and the message “Long URL is unreachable or broken”.
- The dashboard also warns inline and blocks submission when the preview reports an unreachable URL.
- Resubmitting a long URL that already belongs to the user returns the existing short code without creating a duplicate or performing a fresh creation probe.

### Deduplication and reserved aliases

- Deduplication is scoped per user and destination URL. Guest creations share one reserved guest owner, so guests also dedupe against each other and a resubmit never rewrites the first guest's title.
- Resubmitting an already-shortened long URL returns the existing code with HTTP `200` and the UI message “Url already exists”.
- Guests (no access token) may create and preview, rate-limited per IP (10 creates/minute, 20 previews/minute). Their links always expire within 24 hours and reject custom aliases with `403`. An invalid access token is `401`, never a silent guest downgrade. Listing, exporting, and deleting still require the owner account.
- A newly created code returns HTTP `201` and the UI message “Url shortened”.
- If a custom alias is supplied for a URL that already has a code, the existing code is returned rather than creating a second url.
- Reserved custom aliases, in any letter case, are:
  - `health`
  - `assets`
  - `export`
- Reserved or already-taken aliases return `409` with “Short code already exists”.

## 4. Dashboard management

### URL list

The dashboard displays the signed-in user's urls, newest first, with:

- Total saved count, or matching count while filters are active.
- Five urls per page.
- Clickable page numbers with ellipsis windowing for large page counts.
- Guidance for empty states:
  - No urls have been created yet.
  - No urls match the current search or filters.

### Search

- Debounced server-side search.
- Case-insensitive substring matching across:
  - Title
  - Long URL
  - Short code
- Search resets pagination to page 1.
- Results combine with filters and pagination.

### Filters

- Url type:
  - All urls
  - Custom alias
  - Standard/generated
- Expiry:
  - Any expiry
  - Never expires
  - Has expiry
- “Clear search and filters” action appears while filters are active.
- Filtered totals drive pagination correctly.

### Url row contents

Each row shows:

- Title, or “Untitled url” when no title exists.
- Short code linked to the canonical short URL.
- Truncated long URL, with the full value available as a tooltip.
- Metadata tags for creation date and expiry state.
- “Custom alias” tag when applicable.

### Row actions

Each row includes icon-based actions with accessible labels:

- **Share** — uses the native Web Share API where available; falls back to copying the short URL and showing a toast. User cancellation of the native share sheet is silent.
- **QR code** — toggles a QR panel containing:
  - Scannable QR code using the canonical short URL.
  - Short URL text.
  - **Download PNG** button, producing a 1024×1024 PNG with a quiet zone and filename `{short_code}-qrcode.png`.
- **Copy** — copies the canonical short URL; the icon changes to a copied/check state temporarily.
- **Delete** — two-step confirmation using confirm and cancel icons; shows a spinner while deletion is in progress.

Successful creates, copies, shares by fallback, QR downloads, deletions, and exports produce toast notifications. Failures use the dashboard error banner and, where relevant, an error toast near the action.

## 5. User exports

The dashboard provides CSV, JSON, and PDF export buttons for all of the signed-in user's URLs, not only the current page.

### CSV and JSON

- `GET /api/v1/urls/export-data?format=csv`
- `GET /api/v1/urls/export-data?format=json`
- Downloads use `Content-Disposition: attachment`.
- Filenames include a full UTC timestamp, for example `my-urls-2026-12-09_22-27-28.csv`.

### PDF report

- Generated in the browser with jsPDF and jspdf-autotable.
- PDF libraries are lazy-loaded only when a PDF export is requested.
- Includes Shortli logo branding in the header and footer.
- Shows export date and time in the header.
- Shows page numbers in the footer.
- Contains a table of code, title, long URL, type, creation date, and expiry.
- Large tables are capped at 100 rows with an explanatory note.

## 6. Redirects, expiry, and deletion lifecycle

### Redirect resolution

For a short-code request, the backend:

1. Checks the Redis redirect cache when available.
2. Falls back to PostgreSQL/SQLite.
3. Checks whether the URL has expired.
4. Returns the long URL with a `307` redirect.
5. Populates the redirect cache with a TTL capped by the time remaining before expiry.

Both paths use the same resolution logic:

- `/{short_code}`

### Expiry

- A URL may have no expiry or a fixed expiry time.
- Expired URLs are purged:
  - On list, create, export, and admin-stats reads.
  - When an expired short url is visited.
  - Hourly by a background purge loop.
- Before an expired row is deleted, a snapshot is inserted into `expired_urls`.
- After expiry, the short code returns `404`.
- The dashboard displays either the expiry date/time or “Never expires”.

### Explicit deletion

- Only the owner can delete a URL.
- Another user's code and a nonexistent code both return `404`, avoiding ownership disclosure.
- Deletion writes a snapshot to `deleted_urls` before removing the live row.
- Deletion evicts related Redis cache entries.
- Successful deletion returns `204` from the API and produces a “Url deleted” toast in the UI.

### Audit snapshots

Deleted and expired URLs retain:

- Short code
- Long URL
- Title
- Owner username
- Whether the code was a custom alias
- Expiry, when present
- Original URL creation time
- Deletion or purge time, in the respective table

Expiry purges are recorded in their own expired-URL snapshots and are not counted as explicit user deletions.

## 7. Administration

### Access control

- Admin status is configured by the `ADMIN_USERNAME` environment variable.
- The variable accepts one or more comma-separated usernames.
- No database role column or migration is required.
- Non-admin authenticated users receive `403` from admin APIs.
- Non-admins do not see the Admin navigation link.

### Statistics

The admin panel shows nine tiles:

- Total users
- Total urls
- Custom aliases
- Expiring urls
- Expired urls
- Urls last 7 days
- Users last 7 days
- Deleted urls
- Deleted last 7 days
- Deleted users
- Deleted users last 7 days

The stats API also exposes expired-in-last-7-days data for reports.

### Charts and lists

- 14-day bar chart: URLs created per day.
- 14-day bar chart: URLs expired per day.
- 14-day bar chart: URLs deleted per day.
- 14-day bar chart: users deleted per day.
- Charts are responsive and include accessible text summaries.
- Top users ranked by live url count, with proportional bars. Users with zero live urls do not appear in this list.
- Recent URLs with owner, creation date, alias status, and expiry status.
- Recent deletions with owner, deletion date, original creation date, and alias status.
- Recent user deletions with username, account creation date, and deletion date.

Expired URLs remain represented in the created series through their snapshots, so deleting or expiring a recently created URL does not erase its creation activity.

### Admin exports

Admins can export:

- **CSV:** the full live URL table with owner usernames.
- **JSON:** users, live URLs, deleted URL snapshots, and expired URL snapshots.
- **PDF:** client-generated branded report containing summary metrics, top users, live URLs, deleted URLs, expired URLs, and deleted users.

Password hashes are never included in admin exports.

## 8. Header, navigation, and footer

### Header

- Shortli logo links to the landing page.
- Dashboard appears only for authenticated users.
- Admin appears only for administrators.
- On desktop, Dashboard and Admin are inline links.
- On mobile, Dashboard and Admin move into a hamburger menu.
- Logged-out users see a Log in button instead.
- Avatar dropdown provides “My Urls”, an “Account” submenu (Change password, Delete account), and Logout for authenticated users. The mobile menu carries the same Change password and Delete account actions.
- Avatar, Dashboard, Admin, hamburger, and Log in controls are aligned to the same 40px header-control height.

### Footer

- Shortli logo and tagline.
- Footer menu with Home, Dashboard, and Log in links.
- Copyright icon and current year on the left.
- Back-to-top icon link.
- Copyright and back-to-top controls remain on one row on small screens.

## 9. Security and abuse protections

- Argon2 password hashing.
- JWT authentication.
- Login rate limiting.
- Ownership checks on URL deletion and exports.
- Admin authorization through environment-configured usernames.
- Preview and reachability fetches:
  - Allow only HTTP/HTTPS.
  - Block hosts resolving to non-global IP addresses.
  - Revalidate every redirect hop.
  - Apply timeouts and response-size caps.
  - Accept only HTML/XHTML for preview extraction.
- Redis operations are fail-open: unavailable Redis degrades caching rather than blocking core requests.
- CORS origins and database/Redis configuration are environment-driven.

## 10. Data model

### Users

- UUID primary key
- Unique username. The reserved username `__guest__` owns guest-created urls and cannot be registered or logged into.
- Argon2 password hash
- Created and updated timestamps
- Derived `is_admin` property based on environment configuration

### URLs

- Six-character short code primary key
- Long URL
- SHA-256 URL hash used for per-user deduplication
- Optional title
- Optional expiry
- Custom-alias flag
- Owner user ID
- Creation timestamp
- Partial unique index supporting one standard row per user per destination

### Deleted URLs

Append-only audit snapshots written on explicit URL deletion and account deletion.

### Deleted users

Append-only audit snapshots written when an account is deleted. Each snapshot stores the username, original account creation and update times, and deletion time; password hashes are never copied.

### Expired URLs

Append-only audit snapshots written when URLs are purged because their expiry passed.

## 11. API inventory

| Method and path                    | Access               | Purpose                                                             |
| ---------------------------------- | -------------------- | ------------------------------------------------------------------- |
| `POST /api/v1/auth/register`       | Public               | Create an account                                                   |
| `POST /api/v1/auth/login`          | Public, rate-limited | Log in and receive a JWT                                            |
| `POST /api/v1/auth/change-password` | Authenticated, rate-limited | Change password after verifying the current one        |
| `GET /api/v1/auth/me`              | Authenticated        | Get current user                                                    |
| `DELETE /api/v1/auth/me`           | Authenticated        | Delete account and snapshot its URLs                                |
| `POST /api/v1/urls/preview`        | Public, rate-limited | Fetch title, description, tags, reachability, and alias suggestions |
| `POST /api/v1/urls`                | Optional auth        | Create or return the existing short url. Guests: 24-hour expiry cap, no custom alias |
| `GET /api/v1/urls`                 | Authenticated        | List the user's URLs with search, filters, and pagination           |
| `GET /api/v1/urls/export-data`     | Authenticated        | Export only the caller's URLs as CSV or JSON                        |
| `DELETE /api/v1/urls/{short_code}` | Authenticated owner  | Delete a URL and snapshot it                                        |
| `GET /api/v1/admin/stats`          | Admin                | Product-wide statistics, series, lists, and charts data             |
| `GET /api/v1/admin/export-data`    | Admin                | Export users, URLs, deletions, and expirations                      |
| `GET /health`                      | Public               | Health probe                                                        |
| `GET /{short_code}`                | Public               | Canonical root-domain redirect                                      |

Authenticated creation also enforces reachability for new destinations. Preview uses the same public-URL and redirect safeguards.

## 12. Seeding and development data

The backend seed script supports:

- `--users N` — create fake users.
- `--urls N` — create URLs per user when combined with `--users`.
- `--del N` — seed deleted-URL snapshots.
- `--expired N` — seed expired-URL snapshots.
- `--deleted-users N` — seed deleted-user snapshots.
- `--list` — list seeded usernames and the shared seed password.
- `--show USERNAME` — show one seeded user's credentials.

Seeded URL variation includes:

- Some URLs with titles and some without.
- Some generated codes and some flagged as custom aliases.
- Some expiring URLs and some that never expire.
- Backdated user and URL timestamps.
- Deleted-URL snapshots with varied titles, alias flags, expiries, owners, creation times, and deletion times.
- Expired-URL snapshots with creation, expiry, and purge times in valid order.
- Deleted-user snapshots with varied usernames, account ages, and deletion times.

There is intentionally no `--reset` flag in `seed.py`.

## 13. Responsive and accessibility behavior

- Dashboard action buttons wrap below the “Saved urls” heading on small screens.
- Admin charts stack responsively.
- Mobile navigation uses a hamburger menu.
- Icon-only controls have descriptive accessible labels.
- Loading states use spinners and `role="status"` containers.
- Charts expose data through text alternatives.
- Error messages use alert semantics.
- Focus-visible outlines are applied to interactive controls.
- Recent-deletion fallbacks and empty states keep the admin panel understandable with no data.

## 14. Performance characteristics

- PDF generation code is split into a lazy chunk and excluded from the initial bundle.
- Redirects use Redis caching when configured.
- Admin aggregate counts use conditional SQL aggregation instead of one query per metric.
- Expiry purging filters in SQL rather than loading every expiring row into Python.
- Redis client timeouts are bounded to limit hangs during outages.
- GZip compression is enabled for responses at or above 1,000 bytes.
- User list search, filtering, and pagination are performed server-side.

## 15. Test coverage

The backend pytest suite covers:

- Authentication and account deletion
- URL creation, redirects, deduplication, reserved aliases, and broken-URL rejection
- Expiry and purge snapshots
- Explicit deletion snapshots
- Dashboard search, filters, and pagination contracts
- User and admin CSV/JSON exports
- Admin authorization, statistics, charts series, deleted-user snapshots, and recent lists
- URL preview extraction, tagging, alias suggestions, and SSRF protections
- Seed generation, deleted-url seeding, expired-url seeding, and credentials commands

## 16. Explicit non-features and limitations

The current application does **not** provide:

- Click or visit analytics for short urls.
- Editing an existing short url's destination, title, alias, or expiry after creation.
- Bulk create, bulk delete, or bulk export selection beyond all-user/all-admin exports.
- Password reset or email-based account recovery.
- Email verification.
- Profile pictures or avatar image upload.
- Teams, shared workspaces, or per-url sharing permissions.
- API keys for programmatic access.
- Custom domains.
- QR-code colors, embedded logos, custom sizes, or branded QR styling.
- Persisted preview tags or descriptions.
- A working internal `/url/:id` detail page; that route is currently a placeholder, while real short urls resolve through the backend root redirect.
- Client-side `/:id` redirect handling; backend routing handles valid short codes before SPA fallback behavior applies.

## 17. Configuration surface

Relevant environment variables include:

- `DATABASE_URL` — PostgreSQL in hosted deployment; SQLite is the local fallback when unset.
- `REDIS_URL` — optional Redis for caching and shared rate-limit storage.
- `ADMIN_USERNAME` — comma-separated administrator usernames.
- `CORS_ORIGINS` — allowed frontend origins.
- `LOG_LEVEL` — backend stdout log level (`DEBUG` to `CRITICAL`, default `INFO`); request lines are logged without query strings, headers, or secrets.
- `VITE_API_URL` — frontend API base URL.
- `VITE_ACCESS_TOKEN_KEY` — local-storage token key used by a build.

The application requires no database migration step for the separate deleted-URL, expired-URL, and deleted-user snapshot tables because they are created through SQLModel metadata during startup.
