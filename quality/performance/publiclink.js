// QS-1 variation (trade-off of the QS-2 tactic): legitimate visitors of a password-protected public folder.
// Same mix and thresholds as QS-1, on the public-link paths (the ones the rate limit of QS-2 covers).
//   quality/dc run --rm k6 run -e TOKEN=... -e PASSWORD=... /scripts/publiclink.js
import http from "k6/http";
import encoding from "k6/encoding";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL;
const TOKEN = __ENV.TOKEN;
const HEADERS = { "public-token": TOKEN, Authorization: `Basic ${encoding.b64encode(`public:${__ENV.PASSWORD}`)}` };

export const options = {
  insecureSkipTLSVerify: true,
  scenarios: {
    warm_up: { executor: "constant-vus", vus: 1, duration: "10s" },
    load: { executor: "constant-vus", vus: Number(__ENV.VUS || 3), duration: __ENV.DURATION || "60s", startTime: "10s" },
  },
  thresholds: {                                        // the response measure of QS-1, unchanged
    "http_req_duration{scenario:load}": ["p(95)<500"],
    "http_req_failed{scenario:load}": ["rate<0.01"],
    "http_reqs{scenario:load,status:429}": ["count>=0"],   // reported: requests rejected by the rate limit
  },
  summaryTrendStats: ["avg", "min", "med", "p(90)", "p(95)", "p(99)", "max"],
};

const PROPFIND_BODY = `<?xml version="1.0"?>
<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:prop><d:getlastmodified/><d:getcontentlength/><d:resourcetype/><d:getetag/><oc:fileid/></d:prop>
</d:propfind>`;

export default function () {
  const root = `${BASE}/dav/public-files/${TOKEN}`;
  if (Math.random() < 0.8) {                           // 80 % list the shared folder, 20 % download a file
    const res = http.request("PROPFIND", `${root}/`, PROPFIND_BODY,
                             { headers: { ...HEADERS, Depth: "1", "Content-Type": "application/xml" }, tags: { op: "list" } });
    check(res, { "list: 207": (r) => r.status === 207 });
  } else {
    const n = String(1 + Math.floor(Math.random() * 100)).padStart(4, "0");
    const res = http.get(`${root}/file-${n}.txt`, { headers: HEADERS, tags: { op: "download" } });
    check(res, { "download: 200": (r) => r.status === 200 });
  }
  sleep(1);                                            // think time
}
