# Shortli k6 load tests — Douala edition

These scripts measure Shortli **from Douala, Cameroon** against the production deployment in **Virginia (`us-east-1`)**. They are designed to produce metrics without pretending that transatlantic network latency is backend processing time.

## Topology being measured

| Component       | Location                      |
| --------------- | ----------------------------- |
| k6 client       | Douala, Cameroon              |
| FastAPI Cloud   | Virginia, USA (`us-east-1`)   |
| Neon PostgreSQL | AWS US East 1, N. Virginia    |
| Redis           | AWS N. Virginia (`us-east-1`) |

Reference latency from Douala to the production host:

```bash
ping -c 20 shortli.fastapicloud.dev
```

Measured reference: approximately **202 ms minimum, 233 ms average, 339 ms maximum, 0% loss**. A reused HTTPS connection still needs at least one round trip per request, so Douala request durations cannot approach same-region targets such as redirect p50 < 50 ms.

## Scenarios

| Script                      | Purpose                                    | Douala guardrails                                                                         |
| --------------------------- | ------------------------------------------ | ----------------------------------------------------------------------------------------- |
| `k6/redirect-warm.js`       | Repeated redirects for pre-warmed codes    | duration p50 < 1.5 s, p90 < 2.5 s, p95 < 3 s, p99 < 4 s; waiting p50 < 1.2 s, p99 < 3.5 s |
| `k6/redirect-cold.js`       | Redirects for codes not recently requested | same Douala guardrails as warm redirects                                                  |
| `k6/creation-controlled.js` | Authenticated creation of unique URLs      | duration p50 < 2.5 s, p90 < 3.5 s, p95 < 4 s, p99 < 5 s; waiting p50 < 2 s, p99 < 4.5 s   |

Correctness guardrails for every scenario:

- Failed HTTP requests below 1%.
- Check success rate above 99%.
- Zero dropped iterations.

These latency thresholds are **Douala guardrails**, not universal backend SLOs. Record the first valid baseline, then tighten them from observed results.

## Metrics to report

For every run, preserve:

- Date, `RUN_ID`, and script name
- Client location: Douala, Cameroon
- Server regions: FastAPI Cloud, Neon, and Redis in `us-east-1`
- Request count and achieved iterations/second
- HTTP status distribution and failure rate
- `http_req_duration` percentiles: p50, p90, p95, p99
- `http_req_waiting` percentiles (TTFB proxy; still includes network travel after sending)
- `http_req_tls_handshaking` percentiles
- DNS, connecting, receiving, and sending summaries where available
- Ping baseline recorded in the same session

Do not describe `http_req_waiting` as pure application CPU time. It is the closest k6 client-side proxy for server response waiting time, but it still includes transatlantic travel.

## Variables

| Variable                    | Required for         | Meaning                                                           |
| --------------------------- | -------------------- | ----------------------------------------------------------------- |
| `BASE_URL`                  | All                  | `https://shortli.fastapicloud.dev`                                |
| `RUN_ID`                    | Recommended          | Label attached to metrics and created target URLs                 |
| `PRODUCTION_CONFIRMED=true` | Production           | Confirms an approved production test window                       |
| `SMOKE_ONLY=true`           | Optional             | 1 request/second for 10 seconds                                   |
| `ABORT_CONFIRMATION=true`   | Non-smoke production | Confirms an abort owner and live monitoring                       |
| `DURATION`                  | Optional             | Scenario duration                                                 |
| `K6_REDIRECT_CODES`         | Redirects            | Comma-separated real short codes                                  |
| `K6_TOKENS`                 | Creation             | Comma-separated real JWTs for dedicated test users                |
| `K6_TARGET_URL`             | Creation             | Destination base; recommended `https://httpbin.org/html?k6douala` |
| `REDIRECT_RATE`             | Redirects            | Optional requests/second override                                 |
| `CREATION_RATE`             | Creation             | Optional requests/second override                                 |
| `CLIENT_LOCATION`           | Optional             | Defaults to `Douala, Cameroon`                                    |
| `CLIENT_REGION`             | Optional             | Defaults to `AF`                                                  |
| `SERVER_REGION`             | Optional             | Defaults to `us-east-1`                                           |
| `DOUALA_MAX_MS`             | Optional             | Per-request timing-check guardrail; defaults to 5000 ms           |

Never use placeholder tokens such as `token-user-1` or placeholder codes such as `abc123` for baseline results. They produce fast error responses that look like performance data but are not valid measurements.

Never commit or publicly share real tokens. If a token has been pasted into chat, logs, screenshots, or issues, treat it as compromised and rotate it.

## Prepare real test data

1. Create dedicated test users outside k6, such as `k6-baseline`.
2. Log in outside k6 and export only fresh tokens into your shell session.
3. Create real redirect codes with the API or dashboard.
4. For warm redirects, request each code once before timing.
5. For cold redirects, use enough distinct codes for the planned request count.
6. For creation, the script appends a unique `k6douala` query value to `K6_TARGET_URL`. With the recommended httpbin base, destinations resemble:

   ```text
   https://httpbin.org/html?k6douala=baseline-1-1735689600000-1-42-a1b2c3d4
   ```

Creation latency includes Shortli asking its Virginia backend to fetch httpbin.org. Label it accordingly: **creation including an external reachability probe to httpbin.org**. It is not a pure database-write benchmark.

## Run sequence

Record the network baseline first:

```bash
ping -c 20 shortli.fastapicloud.dev
```

Run smoke tests before baselines.

Redirect smoke:

```bash
BASE_URL=https://shortli.fastapicloud.dev \
RUN_ID=smoke-douala-1 \
PRODUCTION_CONFIRMED=true \
SMOKE_ONLY=true \
k6 run load-tests/k6/redirect-warm.js
```

Creation smoke:

```bash
BASE_URL=https://shortli.fastapicloud.dev \
RUN_ID=smoke-creation-douala-1 \
PRODUCTION_CONFIRMED=true \
SMOKE_ONLY=true \
k6 run load-tests/k6/creation-controlled.js
```

Only after smoke checks pass at 100%, run low baselines with an abort owner watching dashboards/logs:

```bash
BASE_URL=https://shortli.fastapicloud.dev \
RUN_ID=baseline-douala-1 \
PRODUCTION_CONFIRMED=true \
ABORT_CONFIRMATION=true \
REDIRECT_RATE=5 \
DURATION=5m \
k6 run load-tests/k6/redirect-warm.js
```

```bash
BASE_URL=https://shortli.fastapicloud.dev \
RUN_ID=baseline-cold-douala-1 \
PRODUCTION_CONFIRMED=true \
ABORT_CONFIRMATION=true \
REDIRECT_RATE=2 \
DURATION=3m \
k6 run load-tests/k6/redirect-cold.js
```

```bash
BASE_URL=https://shortli.fastapicloud.dev \
RUN_ID=baseline-creation-douala-1 \
PRODUCTION_CONFIRMED=true \
ABORT_CONFIRMATION=true \
CREATION_RATE=1 \
DURATION=5m \
k6 run load-tests/k6/creation-controlled.js
```

Abort immediately for sustained errors above 1–2%, a 5xx/429 spike, dropped iterations, Neon connection/CPU pressure, Redis evictions, or visible degradation for real users.

## Resume-safe wording

After a valid run, a defensible bullet follows this pattern:

> Built production-oriented k6 load tests for a FastAPI/PostgreSQL/Redis URL shortener and benchmarked it from Douala, Cameroon against a Virginia (`us-east-1`) deployment; measured **[N]** warm-cache redirects at p50 **[X] ms** / p99 **[Y] ms** and **[N]** creations including an external reachability probe at p50 **[X] ms**, with **[Z]%** failures.

If reporting waiting time, say “server waiting time (TTFB proxy)” rather than “backend processing time,” because the client is transatlantic.

Do not claim:

- Global p99 below 300 ms from Douala to Virginia.
- Maximum throughput or capacity unless a ramp-to-failure test was actually performed.
- Backend-only latency from total request duration.
- Results from placeholder tokens or nonexistent short codes.

## Cleanup

1. Save the k6 summary and record the `RUN_ID`.
2. Revoke or rotate test tokens.
3. Delete dedicated test users through the approved procedure or retain them under your test-data policy.
4. Note deleted-URL audit snapshots when interpreting admin analytics.
5. Review FastAPI Cloud, Neon, and Redis usage/cost.
