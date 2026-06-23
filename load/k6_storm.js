// k6 load test — concurrent-user storm against vLLM chat endpoint.
// Usage: k6 run load/k6_storm.js
//   VLLM_HOST=http://<ip>:8001 VLLM_API_KEY=<key> k6 run load/k6_storm.js
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.VLLM_HOST    || 'http://localhost:8001';
const API_KEY  = __ENV.VLLM_API_KEY || 'changeme';
const MODEL    = __ENV.VLLM_MODEL   || 'hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4';

export const options = {
  stages: [
    { duration: '30s', target: 50  },   // ramp up
    { duration: '1m',  target: 200 },   // ramp to 200 VUs
    { duration: '2m',  target: 200 },   // hold — watch queue fill up
    { duration: '30s', target: 400 },   // spike
    { duration: '30s', target: 0   },   // ramp down
  ],
  thresholds: {
    http_req_failed:   ['rate<0.05'],     // <5 % errors
    http_req_duration: ['p(99)<30000'],   // p99 < 30 s (generous for 400 VU spike)
  },
};

export default function () {
  const payload = JSON.stringify({
    model: MODEL,
    messages: [{ role: 'user', content: 'Write a haiku about parallel inference.' }],
    max_tokens: 128,
  });

  const res = http.post(`${BASE_URL}/v1/chat/completions`, payload, {
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${API_KEY}`,
    },
    timeout: '60s',
  });

  check(res, {
    'status 200':  (r) => r.status === 200,
    'has choices': (r) => r.status === 200 && r.json('choices.0.message.content') !== null,
  });

  sleep(0.1);
}

// writes k6-summary.json in the working directory
export function handleSummary(data) {
  return { 'k6-summary.json': JSON.stringify(data, null, 2) };
}
