// QS-1 (Performance): workload model. Closed: a fixed population of users with think time.
//   quality/dc run --rm k6 run /scripts/load.js                       # QS-1: 20 users, 60 s
//   quality/dc run --rm k6 run -e VUS=100 -e DURATION=30s /scripts/load.js   # variation
import http from "k6/http";
import encoding from "k6/encoding";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL;
const N_USERS = 20;                                    // test users created by setup/users.py
const PASSWORD = "Qs1-Load-Pass!2026";
const UPLOAD = "x".repeat(10 * 1024);                  // 10 KB

export const options = {
  insecureSkipTLSVerify: true,                         // self-signed certificates of the deployment
  scenarios: {
    warm_up: { executor: "constant-vus", vus: 5, duration: "10s" },
    load: { executor: "constant-vus", vus: Number(__ENV.VUS || 20), duration: __ENV.DURATION || "60s",
            startTime: "10s" },
  },
  thresholds: {                                        // the response measure, fixed before running
    "http_req_duration{scenario:load}": ["p(95)<500"],
    "http_req_failed{scenario:load}": ["rate<0.01"],
    // per-operation series, reported for the diagnosis (always pass)
    "http_req_duration{scenario:load,op:list}": ["p(95)<1000000"],
    "http_req_duration{scenario:load,op:upload}": ["p(95)<1000000"],
  },
  summaryTrendStats: ["avg", "min", "med", "p(90)", "p(95)", "p(99)", "max"],
};

const PROPFIND_BODY = `<?xml version="1.0"?>
<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:prop><d:getlastmodified/><d:getcontentlength/><d:resourcetype/><d:getetag/>
    <oc:fileid/><oc:permissions/><oc:size/></d:prop>
</d:propfind>`;

export default function () {
  const user = `loaduser${String(((__VU - 1) % N_USERS) + 1).padStart(2, "0")}`;
  const headers = { Authorization: `Basic ${encoding.b64encode(`${user}:${PASSWORD}`)}` };
  const root = `${BASE}/remote.php/dav/files/${user}`;

  if (Math.random() < 0.8) {                           // mix of operations: 80 % list, 20 % upload
    const res = http.request("PROPFIND", `${root}/qs1/`, PROPFIND_BODY,
                             { headers: { ...headers, Depth: "1", "Content-Type": "application/xml" },
                               tags: { op: "list" } });
    check(res, { "list: 207": (r) => r.status === 207 });
  } else {
    const res = http.put(`${root}/qs1-up/up-${__VU}-${__ITER}.txt`, UPLOAD,
                         { headers, tags: { op: "upload" } });
    check(res, { "upload: 201": (r) => r.status === 201 || r.status === 204 });
  }
  sleep(1);                                            // think time
}
