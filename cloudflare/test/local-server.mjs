// Chay Worker tren may tinh de thu nghiem, khong can tai khoan Cloudflare.
//   node cloudflare/test/local-server.mjs            (cong 8787, token phu huynh: dev-parent-token)
//   PORT=9000 PARENT_TOKEN=abc node cloudflare/test/local-server.mjs
import http from "node:http";
import { fileURLToPath } from "node:url";
import worker from "../src/worker.js";

export class MemKV {
  constructor() { this.m = new Map(); this.ttl = new Map(); }
  async get(key, type) {
    const v = this.m.get(key);
    if (v === undefined) return null;
    return type === "json" ? JSON.parse(v) : v;
  }
  async put(key, value, opts) {
    this.m.set(key, String(value));
    if (opts && opts.expirationTtl) this.ttl.set(key, opts.expirationTtl); else this.ttl.delete(key);
  }
  async delete(key) { this.m.delete(key); }
  async list({ prefix = "" } = {}) {
    return { keys: [...this.m.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) };
  }
}

export function makeEnv(parentToken = "dev-parent-token") {
  return { PARENT_TOKEN: parentToken, NLS_KV: new MemKV() };
}

function startServer(port, env) {
  const server = http.createServer(async (req, res) => {
    const chunks = [];
    for await (const c of req) chunks.push(c);
    const body = chunks.length ? Buffer.concat(chunks) : undefined;
    const request = new Request(`http://127.0.0.1:${port}${req.url}`, {
      method: req.method,
      headers: req.headers,
      body: req.method === "GET" || req.method === "HEAD" ? undefined : body,
    });
    const out = await worker.fetch(request, env);
    res.writeHead(out.status, Object.fromEntries(out.headers));
    res.end(Buffer.from(await out.arrayBuffer()));
  });
  return server.listen(port, "127.0.0.1", () => {
    console.log(`Relay local dang chay: http://127.0.0.1:${port}  (mo trang nay tren trinh duyet de xem)`);
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT || 8787);
  startServer(port, makeEnv(process.env.PARENT_TOKEN || "dev-parent-token"));
}
