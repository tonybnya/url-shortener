export const DEFAULT_ENV = {
  BASE_URL: 'https://shortli.fastapicloud.dev',
  RUN_ID: 'baseline',
  PRODUCTION_CONFIRMED: 'false',
  SMOKE_ONLY: 'false',
  ABORT_CONFIRMATION: 'false',
};

export function requiredEnv(name) {
  const value = __ENV[name];
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`);
  }
  return value;
}

export function parseTokens(value) {
  const tokens = value
    .split(',')
    .map((token) => token.trim())
    .filter(Boolean);
  if (tokens.length === 0) {
    throw new Error('K6_TOKENS must contain at least one bearer token');
  }
  return tokens;
}

export function assertProductionSafety() {
  const baseUrl = requiredEnv('BASE_URL');
  const protocol = /^https:/i.test(baseUrl) ? 'https:' : '';

  if (protocol !== 'https:') {
    throw new Error('BASE_URL must use HTTPS for production load tests');
  }

  const host = baseUrl
    .replace(/^https:\/\//i, '')
    .split('/')[0]
    .split('@')
    .pop()
    .split(':')[0]
    .toLowerCase();
  if (host !== 'shortli.fastapicloud.dev') {
    return;
  }

  if (__ENV.PRODUCTION_CONFIRMED !== 'true') {
    throw new Error(
      'Refusing to run against production without PRODUCTION_CONFIRMED=true',
    );
  }

  if (
    __ENV.SMOKE_ONLY !== 'true' &&
    __ENV.ABORT_CONFIRMATION !== 'true'
  ) {
    throw new Error(
      'Non-smoke production runs require ABORT_CONFIRMATION=true after confirming an abort owner and monitoring window',
    );
  }
}

export function rate(value, fallback) {
  const parsed = Number.parseFloat(value ?? '');
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export function thresholdConfig(extra = {}) {
  return {
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
    dropped_iterations: ['count==0'],
    ...extra,
  };
}

export function clientTags(testName) {
  return {
    client_location: __ENV.CLIENT_LOCATION || 'Douala, Cameroon',
    client_region: __ENV.CLIENT_REGION || 'AF',
    server_region: __ENV.SERVER_REGION || 'us-east-1',
    test_name: testName,
    run_id: __ENV.RUN_ID || 'baseline',
  };
}

export function timingChecks(response) {
  const timings = response.timings;
  return {
    'request completed within guardrail': () =>
      timings.duration < Number.parseInt(__ENV.DOUALA_MAX_MS || '5000', 10),
  };
}
