import http from "k6/http";
import { check } from "k6";
import {
  assertProductionSafety,
  clientTags,
  rate,
  requiredEnv,
  thresholdConfig,
  timingChecks,
} from "./options.js";

assertProductionSafety();

const baseUrl = requiredEnv("BASE_URL").replace(/\/$/, "");
const codes = requiredEnv("K6_REDIRECT_CODES")
  .split(",")
  .map((code) => code.trim())
  .filter(Boolean);

if (codes.length === 0) {
  throw new Error("K6_REDIRECT_CODES must contain at least one short code");
}

const smokeOnly = __ENV.SMOKE_ONLY === "true";
const targetRate = rate(__ENV.REDIRECT_RATE, 5);

export const options = {
  scenarios: {
    redirect_warm: {
      executor: "constant-arrival-rate",
      rate: smokeOnly ? 1 : targetRate,
      timeUnit: "1s",
      duration: smokeOnly ? "10s" : __ENV.DURATION || "5m",
      // Long-haul iterations can exceed one second; size VUs for the rate.
      preAllocatedVUs: smokeOnly ? 5 : 20,
      maxVUs: smokeOnly ? 5 : Math.max(20, Math.ceil(targetRate * 4)),
    },
  },
  thresholds: thresholdConfig({
    http_req_duration: [
      "p(50)<1500",
      "p(90)<2500",
      "p(95)<3000",
      "p(99)<4000",
    ],
    http_req_waiting: [
      "p(50)<1200",
      "p(90)<2000",
      "p(95)<2500",
      "p(99)<3500",
    ],
    http_req_tls_handshaking: ["p(95)<1500", "p(99)<2500"],
  }),
  tags: clientTags("redirect-warm"),
};

export default function () {
  const code = codes[( (__VU + __ITER) % codes.length)];

  const response = http.get(`${baseUrl}/${code}`, {
    redirects: 0,
    tags: { scenario: "redirect_warm" },
  });

  check(response, {
    "redirect returns 307": (res) => res.status === 307,
    "redirect has a location": (res) => Boolean(res.headers.Location),
    ...timingChecks(response),
  });
}
