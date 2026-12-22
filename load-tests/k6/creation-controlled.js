import http from 'k6/http';
import { check } from 'k6';
import {
  assertProductionSafety,
  clientTags,
  parseTokens,
  rate,
  requiredEnv,
  thresholdConfig,
  timingChecks,
} from './options.js';

assertProductionSafety();

const baseUrl = requiredEnv('BASE_URL').replace(/\/$/, '');
const targetBaseUrl = requiredEnv('K6_TARGET_URL').replace(/\/$/, '');
const tokens = parseTokens(requiredEnv('K6_TOKENS'));

const smokeOnly = __ENV.SMOKE_ONLY === 'true';
const targetRate = rate(__ENV.CREATION_RATE, 1);

export const options = {
  scenarios: {
    creation_controlled: {
      executor: 'constant-arrival-rate',
      rate: smokeOnly ? 1 : targetRate,
      timeUnit: '1s',
      duration: smokeOnly ? '10s' : __ENV.DURATION || '5m',
      // Long-haul iterations can exceed one second; size VUs for the rate.
      preAllocatedVUs: smokeOnly ? 5 : 10,
      maxVUs: smokeOnly ? 5 : Math.max(10, Math.ceil(targetRate * 4)),
    },
  },
  thresholds: thresholdConfig({
    http_req_duration: [
      'p(50)<2500',
      'p(90)<3500',
      'p(95)<4000',
      'p(99)<5000',
    ],
    http_req_waiting: [
      'p(50)<2000',
      'p(90)<3000',
      'p(95)<3500',
      'p(99)<4500',
    ],
    http_req_tls_handshaking: ['p(95)<1500', 'p(99)<2500'],
  }),
  tags: clientTags('creation-controlled'),
};

function uniqueTarget() {
  const runId = (__ENV.RUN_ID || 'baseline').replace(/[^a-zA-Z0-9_-]/g, '-');
  const unique = `${Date.now()}-${__VU}-${__ITER}-${Math.random()
    .toString(36)
    .slice(2, 10)}`;
  const separator = targetBaseUrl.includes('?') ? '&' : '?';
  return `${targetBaseUrl}${separator}k6douala=${runId}-${unique}`;
}

export default function () {
  const token = tokens[__VU % tokens.length];
  const longUrl = uniqueTarget();

  const response = http.post(
    `${baseUrl}/api/v1/urls`,
    JSON.stringify({ long_url: longUrl }),
    {
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      tags: { scenario: 'creation_controlled' },
    },
  );

  check(response, {
    'creation succeeds with 201': (res) => res.status === 201,
    'creation returns a short code': (res) => {
      try {
        return typeof res.json('short_code') === 'string';
      } catch (_) {
        return false;
      }
    },
    ...timingChecks(response),
  });
}
