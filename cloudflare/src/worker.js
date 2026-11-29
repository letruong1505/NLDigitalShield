// Nam Linh Digital Shield - relay tren Cloudflare Worker (v1.1)
// May con hoi dinh ky (sync), phu huynh duyet/cong gio qua trang web. Khong luu lich su web hay anh.
//
// Bien moi truong (secret):  PARENT_TOKEN   - mat khau de phu huynh dang nhap trang web va ghep may
// Binding KV:                NLS_KV         - luu trang thai thiet bi, lenh, yeu cau xin gio

const PAGE = `<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nam Linh Shield - Phu huynh</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--fg:#1d2330;--muted:#66707f;--accent:#2563eb;--bad:#b91c1c;--track:#e5e7eb}
@media (prefers-color-scheme: dark){:root{--bg:#0f1218;--card:#181d27;--fg:#e8ebf1;--muted:#9aa3b2;--accent:#60a5fa;--track:#2a3142}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,sans-serif}
main{max-width:560px;margin:0 auto;padding:16px}
h1{font-size:20px;margin:8px 0 12px}
.card{background:var(--card);border-radius:12px;padding:14px;margin:12px 0;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center}
button{font:inherit;border:0;border-radius:8px;padding:9px 12px;background:var(--accent);color:#fff;cursor:pointer}
button.ghost{background:transparent;color:var(--accent);border:1px solid var(--accent)}
button.danger{background:var(--bad)}
.muted{color:var(--muted);font-size:14px}
.bar{height:8px;background:var(--track);border-radius:4px;overflow:hidden;margin-top:8px}
.bar>div{height:100%;background:var(--accent)}
#msg{min-height:22px;color:var(--muted)}
</style></head><body><main>
<h1>Nam Linh Digital Shield</h1>
<div class="row"><button id="refresh">Làm mới</button><button class="ghost" id="logout">Xóa token trên máy này</button></div>
<p id="msg"></p>
<div id="list"></div>
</main>
<script>
var KEY = "nls_token";
function $(id){ return document.getElementById(id); }
function getToken(){ try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } }
function setToken(t){ try { if (t) localStorage.setItem(KEY, t); else localStorage.removeItem(KEY); } catch (e) {} }
var token = getToken();
function el(tag, props, kids){
  var n = document.createElement(tag);
  if (props) for (var k in props) {
    if (k === "class") n.className = props[k];
    else if (k === "onclick") n.onclick = props[k];
    else n.setAttribute(k, props[k]);
  }
  (kids || []).forEach(function (c) { n.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
  return n;
}
function fmtTime(ts){ return ts ? new Date(ts).toLocaleString("vi-VN") : "chua co"; }
async function api(path, body){
  if (!token) { token = prompt("Nhap token phu huynh:") || ""; setToken(token); }
  var res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: { "authorization": "Bearer " + token, "content-type": "application/json" },
    body: body ? JSON.stringify(body) : undefined
  });
  if (res.status === 401) { token = ""; setToken(""); throw new Error("Token sai hoac chua nhap."); }
  var data = await res.json().catch(function () { return {}; });
  if (!res.ok) throw new Error(data.error || ("Loi " + res.status));
  return data;
}
async function send(deviceId, body, okMsg){
  try {
    await api("/api/parent/command", Object.assign({ device_id: deviceId }, body));
    $("msg").textContent = okMsg;
    await refresh();
  } catch (e) { $("msg").textContent = e.message; }
}
async function refresh(){
  try {
    var data = await api("/api/parent/devices");
    var list = $("list"); list.replaceChildren();
    if (!data.devices.length) list.appendChild(el("p", { class: "muted" }, ["Chua co may nao. Hay ghep doi tren may con."]));
    data.devices.forEach(function (d) { list.appendChild(renderDevice(d)); });
    $("msg").textContent = "Cap nhat luc " + new Date().toLocaleTimeString("vi-VN");
  } catch (e) { $("msg").textContent = e.message; }
}
function renderDevice(d){
  var s = d.status || {};
  var pct = s.limit_minutes ? Math.min(100, Math.round(100 * (s.used_minutes || 0) / s.limit_minutes)) : 0;
  var card = el("div", { class: "card" }, [
    el("strong", null, [d.name || d.id]),
    el("div", { class: "muted" }, ["Trang thai: " + (s.state || "chua co") + " | Cap nhat: " + fmtTime(d.last_seen)]),
    el("div", null, ["Da dung " + (s.used_minutes || 0) + " / " + (s.limit_minutes || 0) + " phut hom nay"]),
    el("div", { class: "bar" }, [el("div", { style: "width:" + pct + "%" })])
  ]);
  (d.requests || []).forEach(function (r) {
    card.appendChild(el("div", { class: "row" }, [
      el("span", null, ["Xin them " + r.minutes + " phut (" + fmtTime(r.created) + ")"]),
      el("button", { onclick: function () { send(d.id, { type: "grant_minutes", minutes: r.minutes, request_id: r.id }, "Da duyet " + r.minutes + " phut."); } }, ["Duyet"]),
      el("button", { class: "ghost", onclick: function () { send(d.id, { type: "deny_request", request_id: r.id }, "Da tu choi."); } }, ["Tu choi"])
    ]));
  });
  card.appendChild(el("div", { class: "row" }, [
    el("button", { class: "ghost", onclick: function () { send(d.id, { type: "grant_minutes", minutes: 15 }, "Da cong 15 phut."); } }, ["+15 phut"]),
    el("button", { class: "ghost", onclick: function () { send(d.id, { type: "grant_minutes", minutes: 30 }, "Da cong 30 phut."); } }, ["+30 phut"]),
    el("button", { class: "danger", onclick: function () { send(d.id, { type: "lock_now" }, "Da gui lenh khoa."); } }, ["Khoa ngay"])
  ]));
  return card;
}
$("refresh").onclick = refresh;
$("logout").onclick = function () { token = ""; setToken(""); $("msg").textContent = "Da xoa token tren may nay."; };
refresh();
setInterval(function () { if (token) refresh(); }, 30000);
</script></body></html>`;

const DEVICE_ID_RE = /^dev-[a-f0-9]{12}$/;
const MAX_MINUTES = 240;
const PARENT_COMMANDS = new Set(["grant_minutes", "lock_now", "deny_request", "emergency_lock", "emergency_unlock"]);

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}

function html(body) {
  return new Response(body, {
    headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
  });
}

function bearer(req) {
  const h = req.headers.get("authorization") || "";
  return h.startsWith("Bearer ") ? h.slice(7) : "";
}

async function sha256hex(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

const PAIR_TTL_MS = 10 * 60 * 1000;
const PAIR_CODE_RE = /^[0-9]{8}$/;

// Phu huynh: token chung (PARENT_TOKEN) hoac token cap rieng khi ghep bang QR (luu bang hash).
async function isParent(req, env) {
  const t = bearer(req);
  if (!t) return false;
  if (env.PARENT_TOKEN && t === env.PARENT_TOKEN) return true;
  const rec = await env.NLS_KV.get("ptok:" + (await sha256hex(t)), "json");
  return Boolean(rec);
}

function newPairCode() {
  const n = crypto.getRandomValues(new Uint32Array(1))[0] % 100000000;
  return String(n).padStart(8, "0");
}

function newParentToken() {
  return [...crypto.getRandomValues(new Uint8Array(32))].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function readJson(req) {
  try {
    return await req.json();
  } catch {
    return null;
  }
}

async function getDevice(env, id) {
  return env.NLS_KV.get("dev:" + id, "json");
}

// Danh sach id may (khong dung KV list: goi list bi gioi han 1000 lan/ngay tren goi mien phi).
const DEV_INDEX = "devidx";

async function getDeviceIds(env) {
  const ids = await env.NLS_KV.get(DEV_INDEX, "json");
  return Array.isArray(ids) ? ids : [];
}

async function putDevice(env, id, dev) {
  await env.NLS_KV.put("dev:" + id, JSON.stringify(dev));
  const ids = await getDeviceIds(env);
  if (!ids.includes(id)) {
    ids.push(id);
    await env.NLS_KV.put(DEV_INDEX, JSON.stringify(ids));
  }
}

async function authDevice(req, env) {
  const id = req.headers.get("x-device-id") || "";
  if (!DEVICE_ID_RE.test(id)) return null;
  const dev = await getDevice(env, id);
  if (!dev) return null;
  const h = await sha256hex(bearer(req));
  return h === dev.secret_hash ? { id, dev } : null;
}

function pickSnapshot(sn) {
  if (!sn || typeof sn !== "object") return null;
  const str = (v, n) => String(v == null ? "" : v).slice(0, n);
  const num = (v) => Number(v) || 0;
  const list = (arr, n, fn) => (Array.isArray(arr) ? arr.slice(0, n).map(fn) : []);
  const gq = sn.game_quota || {};
  return {
    top_apps: list(sn.top_apps, 10, (a) => ({ name: str(a.name, 120), minutes: num(a.minutes) })),
    dns_hits: list(sn.dns_hits, 20, (h) => ({
      host: str(h.host, 253), count: num(h.count), first: str(h.first, 5), last: str(h.last, 5),
    })),
    game_quota: { limit_minutes: num(gq.limit_minutes), used_minutes: num(gq.used_minutes) },
    games: list(sn.games, 100, (g) => ({ name: str(g.name, 120), source: str(g.source, 20) })),
    current_app: sn.current_app && sn.current_app.name ? { name: str(sn.current_app.name, 120) } : null,
  };
}

function pickStatus(s) {
  return {
    date: String(s.date || "").slice(0, 10),
    used_minutes: Number(s.used_minutes) || 0,
    limit_minutes: Number(s.limit_minutes) || 0,
    state: String(s.state || "").slice(0, 30),
    snapshot: pickSnapshot(s.snapshot),
  };
}

function publicDevice(id, dev) {
  return {
    id,
    name: dev.name,
    status: dev.status,
    last_seen: dev.last_seen,
    requests: dev.requests,
    commands: dev.commands,
  };
}

export default {
  async fetch(req, env) {
    const { pathname: p } = new URL(req.url);
    const m = req.method;
    try {
      if (m === "GET" && p === "/") return html(PAGE);

      // Phu huynh ghep may: gui device_id + secret (secret do may con tao ra).
      if (m === "POST" && p === "/api/device/register") {
        if (!(await isParent(req, env))) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id) || typeof b.secret !== "string" || b.secret.length < 32) {
          return json({ error: "bad request" }, 400);
        }
        const existing = await getDevice(env, b.device_id);
        const dev = {
          name: String(b.name || "May con").slice(0, 60),
          secret_hash: await sha256hex(b.secret),
          status: existing ? existing.status : null,
          last_seen: existing ? existing.last_seen : null,
          commands: existing ? existing.commands : [],
          requests: existing ? existing.requests : [],
          created: existing ? existing.created : Date.now(),
        };
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, device_id: b.device_id });
      }

      // May con dong bo: gui trang thai + ack cac lenh da ap dung, nhan lai lenh dang cho.
      if (m === "POST" && p === "/api/device/sync") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const b = (await readJson(req)) || {};
        const acks = Array.isArray(b.acks) ? b.acks.filter((x) => typeof x === "string") : [];
        const { dev } = auth;
        dev.commands = dev.commands.filter((c) => !acks.includes(c.id));
        if (b.status && typeof b.status === "object") dev.status = pickStatus(b.status);
        dev.last_seen = Date.now();
        await putDevice(env, auth.id, dev);
        return json({ commands: dev.commands });
      }

      // May con tao ma ghep 8 so cho app phu huynh (dung 1 lan, het han sau 10 phut).
      if (m === "POST" && p === "/api/device/pair-code") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        let code = newPairCode();
        while (await env.NLS_KV.get("pair:" + code)) code = newPairCode();
        await env.NLS_KV.put("pair:" + code, JSON.stringify({
          device_id: auth.id, exp: Date.now() + PAIR_TTL_MS, fails: 0,
        }));
        return json({ code, expires_in: PAIR_TTL_MS / 1000 });
      }

      // App phu huynh doi ma ghep lay token rieng. Khong can token truoc do.
      if (m === "POST" && p === "/api/parent/pair") {
        const b = await readJson(req);
        const code = String((b && b.code) || "").trim();
        if (!PAIR_CODE_RE.test(code)) return json({ error: "ma khong hop le" }, 400);
        const rec = await env.NLS_KV.get("pair:" + code, "json");
        if (!rec || Date.now() > rec.exp) {
          if (rec) await env.NLS_KV.delete("pair:" + code);
          return json({ error: "ma sai hoac da het han" }, 404);
        }
        await env.NLS_KV.delete("pair:" + code);
        const token = newParentToken();
        await env.NLS_KV.put("ptok:" + (await sha256hex(token)), JSON.stringify({ created: Date.now() }));
        return json({ token, device_id: rec.device_id });
      }

      // May con xin them gio.
      if (m === "POST" && p === "/api/device/request") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        const minutes = Number(b && b.minutes);
        if (!Number.isInteger(minutes) || minutes < 1 || minutes > MAX_MINUTES) {
          return json({ error: "minutes phai la so nguyen 1-240" }, 400);
        }
        const { dev } = auth;
        dev.requests.push({ id: crypto.randomUUID(), minutes, created: Date.now() });
        dev.requests = dev.requests.slice(-20);
        await putDevice(env, auth.id, dev);
        return json({ ok: true, pending: dev.requests.length });
      }

      // Phu huynh xem danh sach may.
      if (m === "GET" && p === "/api/parent/devices") {
        if (!(await isParent(req, env))) return json({ error: "unauthorized" }, 401);
        const ids = await getDeviceIds(env);
        const devices = [];
        for (const id of ids) {
          const dev = await getDevice(env, id);
          if (dev) devices.push(publicDevice(id, dev));
        }
        return json({ devices });
      }

      // Phu huynh gui lenh: cong gio, khoa ngay, hoac tu choi yeu cau.
      if (m === "POST" && p === "/api/parent/command") {
        if (!(await isParent(req, env))) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id) || !PARENT_COMMANDS.has(b.type)) {
          return json({ error: "bad request" }, 400);
        }
        const dev = await getDevice(env, b.device_id);
        if (!dev) return json({ error: "khong tim thay may" }, 404);

        if (b.request_id) dev.requests = dev.requests.filter((r) => r.id !== b.request_id);

        if (b.type === "deny_request") {
          await putDevice(env, b.device_id, dev);
          return json({ ok: true });
        }

        const cmd = { id: crypto.randomUUID(), type: b.type, created: Date.now() };
        if (b.type === "grant_minutes") {
          const minutes = Number(b.minutes);
          if (!Number.isInteger(minutes) || minutes < 1 || minutes > MAX_MINUTES) {
            return json({ error: "minutes phai la so nguyen 1-240" }, 400);
          }
          cmd.minutes = minutes;
        }
        dev.commands.push(cmd);
        dev.commands = dev.commands.slice(-50);
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, command: cmd });
      }

      return json({ error: "not found" }, 404);
    } catch (err) {
      return json({ error: "loi may chu", detail: String(err && err.message) }, 500);
    }
  },
};
