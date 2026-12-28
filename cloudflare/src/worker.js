// Nam Linh Shield - relay tren Cloudflare Worker (v1.1)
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
<h1>Nam Linh Shield</h1>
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
    if (r.type === "app") {
      card.appendChild(el("div", { class: "row" }, [
        el("span", null, ["Vua cai " + r.label + " (dang khoa)"]),
        el("button", { onclick: function () { send(d.id, { type: "allow_app", pkg: r.pkg, request_id: r.id }, "Da cho phep."); } }, ["Cho phep"]),
        el("button", { class: "ghost", onclick: function () { send(d.id, { type: "deny_app", pkg: r.pkg, request_id: r.id }, "Da chan."); } }, ["Chan"])
      ]));
      return;
    }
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
const PARENT_COMMANDS = new Set(["grant_minutes", "lock_now", "deny_request", "emergency_lock", "emergency_unlock", "scan_games",
  "allow_app", "deny_app"]);
// Ten goi ung dung Android (vd. com.vng.game), dung cho duyet ung dung moi cai.
const PKG_RE = /^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$/;

// Khoa TOTP do relay tao va chi giao cho app phu huynh. May con khong bao gio nhan khoa nay.
const B32_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
const B32_RE = /^[A-Z2-7]{16,64}$/;
const TOTP_STEP_S = 30;
const TOTP_DIGITS = 6;
const EMERGENCY_WINDOW_S = 300;
const EMERGENCY_DIGITS = 8;
const VERIFY_MAX_FAILS = 5;
const VERIFY_LOCK_MS = 10 * 60 * 1000;

function base32Encode(bytes) {
  let bits = 0;
  let value = 0;
  let out = "";
  for (const b of bytes) {
    value = ((value << 8) | b) & 0xffff;
    bits += 8;
    while (bits >= 5) {
      out += B32_ALPHABET[(value >>> (bits - 5)) & 31];
      bits -= 5;
    }
    value &= (1 << bits) - 1;
  }
  if (bits > 0) out += B32_ALPHABET[(value << (5 - bits)) & 31];
  return out;
}

function base32Decode(s) {
  let bits = 0;
  let value = 0;
  const out = [];
  for (const ch of s.toUpperCase().replace(/=+$/, "")) {
    const i = B32_ALPHABET.indexOf(ch);
    if (i < 0) throw new Error("base32 khong hop le");
    value = ((value << 5) | i) & 0xffff;
    bits += 5;
    if (bits >= 8) {
      bits -= 8;
      out.push((value >>> bits) & 0xff);
      value &= (1 << bits) - 1;
    }
  }
  return new Uint8Array(out);
}

async function hotp(secret, counter, digits) {
  const key = await crypto.subtle.importKey(
    "raw", base32Decode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"],
  );
  const buf = new ArrayBuffer(8);
  new DataView(buf).setBigUint64(0, BigInt(counter));
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, buf));
  const off = sig[sig.length - 1] & 0x0f;
  const bin = ((sig[off] & 0x7f) << 24) | ((sig[off + 1] & 0xff) << 16)
    | ((sig[off + 2] & 0xff) << 8) | (sig[off + 3] & 0xff);
  return String(bin % 10 ** digits).padStart(digits, "0");
}

// Ma 6 so cua may ±1 chu ky (lech dong ho nho), khop voi shield/totp.py.
async function verifyTotp(secret, code, nowMs) {
  if (!/^[0-9]{6}$/.test(code)) return false;
  const counter = Math.floor(nowMs / 1000 / TOTP_STEP_S);
  let ok = false;
  for (const drift of [-1, 0, 1]) {
    if ((await hotp(secret, counter + drift, TOTP_DIGITS)) === code) ok = true;
  }
  return ok;
}

// Ma khan cap 8 so, cua so 5 phut, khop voi shield/emergency.py va Totp.emergencyCode.
function emergencyAt(secret, nowMs) {
  return hotp(secret, Math.floor(nowMs / 1000 / EMERGENCY_WINDOW_S), EMERGENCY_DIGITS);
}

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


// ---- Gia dinh (v1.5): moi phu huynh chi thay may cua gia dinh minh, khong can dang ky ----
// Lan dau phu huynh quet QR cua may con: relay tao mot gia dinh moi va cap token rieng.
// Quet them may khac bang app da co token: may moi vao cung gia dinh. Phu huynh thu hai vao
// gia dinh bang ma moi (invite). Token cu (truoc 1.5) va may chua co gia dinh thuoc gia dinh "legacy".
// PARENT_TOKEN (token chung cua chu he thong) la quan tri, thay moi may.
const LEGACY_FAMILY = "legacy";
const INVITE_TTL_MS = 10 * 60 * 1000;

async function parentAuth(req, env) {
  const t = bearer(req);
  if (!t) return null;
  if (env.PARENT_TOKEN && t === env.PARENT_TOKEN) return { admin: true, family: null };
  const rec = await env.NLS_KV.get("ptok:" + (await sha256hex(t)), "json");
  if (!rec) return null;
  return { admin: false, family: rec.family || LEGACY_FAMILY };
}

function familyOf(dev) {
  return dev.family || LEGACY_FAMILY;
}

function canSee(pa, dev) {
  return Boolean(pa && dev && (pa.admin || familyOf(dev) === pa.family));
}

async function issueParentToken(env, family) {
  const token = newParentToken();
  await env.NLS_KV.put("ptok:" + (await sha256hex(token)), JSON.stringify({ created: Date.now(), family }));
  return token;
}

// Gioi han so lan goi moi gio theo IP (chong do ma).
async function overLimit(req, env, prefix, max) {
  const ip = req.headers.get("cf-connecting-ip") || "local";
  const key = prefix + ":" + (await sha256hex(ip));
  const n = Number(await env.NLS_KV.get(key)) || 0;
  if (n >= max) return true;
  await env.NLS_KV.put(key, String(n + 1), { expirationTtl: 3600 });
  return false;
}

const RESET_TTL_MS = 10 * 60 * 1000;

function randomHex(n) {
  return [...crypto.getRandomValues(new Uint8Array(n))].map((b) => b.toString(16).padStart(2, "0")).join("");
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

// May tu dang ky (dien thoai cua con, v1.5) chua duoc phu huynh nhan: tu xoa sau 2 ngay va
// khong nam trong danh sach may cua phu huynh. Ghep QR xong thi claimed = true.
const UNCLAIMED_TTL_S = 2 * 24 * 3600;
const ENROLL_PER_HOUR = 20;

async function putDevice(env, id, dev) {
  if (dev.claimed === false) {
    await env.NLS_KV.put("dev:" + id, JSON.stringify(dev), { expirationTtl: UNCLAIMED_TTL_S });
    return;
  }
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
    games: list(sn.games, 300, (g) => ({ name: str(g.name, 120), source: str(g.source, 20), exe: str(g.exe, 120) })),
    current_app: sn.current_app && sn.current_app.name ? { name: str(sn.current_app.name, 120) } : null,
    // v1.5: dien thoai Android cua con gui vi tri gan nhat (lam tron ~1 m) va nen tang.
    location: pickLocation(sn.location),
    platform: sn.platform === "android" ? "android" : "windows",
  };
}

function pickLocation(l) {
  if (!l || typeof l !== "object") return null;
  const lat = Number(l.lat);
  const lng = Number(l.lng);
  if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return null;
  return {
    lat: Math.round(lat * 1e5) / 1e5,
    lng: Math.round(lng * 1e5) / 1e5,
    acc: Math.max(0, Math.min(100000, Math.round(Number(l.acc) || 0))),
    at: String(l.at == null ? "" : l.at).slice(0, 20),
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

const HHMM_RE = /^([01]\d|2[0-3]):[0-5]\d$/;
const MAX_POLICY_SITES = 300;
const DOMAIN_RE = /^(?=.{4,253}$)([a-z0-9-]+\.)+[a-z]{2,63}$/;
const EXE_RE = /^[A-Za-z0-9 _.+()-]{1,120}\.exe$/i;

// Chinh sach do phu huynh dat tren dien thoai. May con se tai ve va ap dung.
function cleanPolicy(p) {
  if (!p || typeof p !== "object") throw new Error("chinh sach khong hop le");
  const int = (v, lo, hi, def) => {
    if (v === undefined) return def;
    const n = Number(v);
    if (!Number.isInteger(n) || n < lo || n > hi) throw new Error("so khong hop le");
    return n;
  };
  const bool = (v, def) => (v === undefined ? def : Boolean(v));
  const time = (v, def) => {
    if (v === undefined) return def;
    if (typeof v !== "string" || !HHMM_RE.test(v)) throw new Error("gio khong hop le");
    return v;
  };
  let games = [];
  if (p.blocked_games !== undefined) {
    if (!Array.isArray(p.blocked_games) || p.blocked_games.length > 300) throw new Error("danh sach game khong hop le");
    const seen = new Set();
    for (const g of p.blocked_games) {
      if (typeof g !== "string") throw new Error("ten game khong hop le");
      const name = g.trim().slice(0, 120);
      if (name && !seen.has(name.toLowerCase())) { seen.add(name.toLowerCase()); games.push(name); }
    }
  }
  const sites = [];
  if (p.blocked_sites !== undefined) {
    if (!Array.isArray(p.blocked_sites) || p.blocked_sites.length > MAX_POLICY_SITES) throw new Error("danh sach trang web khong hop le");
    for (const d of p.blocked_sites) {
      const host = String(d || "").trim().toLowerCase();
      if (!DOMAIN_RE.test(host)) throw new Error("ten mien khong hop le");
      if (!sites.includes(host)) sites.push(host);
    }
  }
  const apps = [];
  if (p.blocked_apps !== undefined) {
    if (!Array.isArray(p.blocked_apps) || p.blocked_apps.length > 300) throw new Error("danh sach ung dung khong hop le");
    for (const e of p.blocked_apps) {
      const exe = String(e || "").trim();
      if (!EXE_RE.test(exe)) throw new Error("ten ung dung khong hop le");
      if (!apps.some((x) => x.toLowerCase() === exe.toLowerCase())) apps.push(exe);
    }
  }
  // Ten game/ung dung phu huynh tu nhap (vd. game danh bai doi thuong): may con chan theo ten.
  const names = [];
  if (p.blocked_names !== undefined) {
    if (!Array.isArray(p.blocked_names) || p.blocked_names.length > 100) throw new Error("danh sach ten khong hop le");
    for (const n of p.blocked_names) {
      const name = String(n || "").trim().replace(/\s+/g, " ");
      if (name.length < 2 || name.length > 60 || /[<>"\\]/.test(name)) throw new Error("ten game khong hop le");
      if (!names.some((x) => x.toLowerCase() === name.toLowerCase())) names.push(name);
    }
  }
  return {
    blocked_sites: sites,
    blocked_apps: apps,
    blocked_names: names,
    block_adult: bool(p.block_adult, true),
    block_social: bool(p.block_social, false),
    block_video: bool(p.block_video, false),
    block_game_web: bool(p.block_game_web, false),
    safe_search: bool(p.safe_search, true),
    approve_new_apps: bool(p.approve_new_apps, true),
    block_play_store: bool(p.block_play_store, false),
    daily_limit_minutes: int(p.daily_limit_minutes, 0, 1440, 120),
    start: time(p.start, "07:00"),
    end: time(p.end, "21:00"),
    game_quota_minutes: int(p.game_quota_minutes, 0, 1440, 0),
    blocked_games: games,
    block_youtube: bool(p.block_youtube, true),
    block_shorts: bool(p.block_shorts, true),
    block_gambling: bool(p.block_gambling, true),
    track_apps: bool(p.track_apps, true),
  };
}

// ---- Mua ban quyen trong app phu huynh (v1.5) ----
// Gia dat bang bien moi truong PRICE_PC / PRICE_PHONE (dong, de trong = chua mo ban).
// Thanh toan chuyen khoan qua SePay: webhook /api/shop/sepay xac nhan, bao ve bang SEPAY_API_KEY.
const PRODUCTS = {
  pc: { name: "Máy tính Windows của con", platform: "windows", env: "PRICE_PC" },
  phone: { name: "Điện thoại Android của con", platform: "android", env: "PRICE_PHONE" },
};
const ORDER_RE = /NLS[A-Z0-9]{6}/;
const DAY_MS = 24 * 3600 * 1000;

function priceOf(env, product) {
  const n = Number(String(env[PRODUCTS[product].env] || "").replace(/[^0-9]/g, ""));
  return Number.isInteger(n) && n >= 1000 ? n : null;
}

function licenseMonths(env) {
  const n = Number(env.LICENSE_MONTHS);
  return Number.isInteger(n) && n >= 1 && n <= 36 ? n : 12;
}

function shopOpen(env) {
  return Boolean(env.BANK_ACC && env.BANK_NAME);
}

function platformOf(dev) {
  const sn = dev && dev.status && dev.status.snapshot;
  return dev.platform || (sn && sn.platform) || "windows";
}

function newOrderCode() {
  const abc = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  return "NLS" + [...crypto.getRandomValues(new Uint8Array(6))].map((b) => abc[b % abc.length]).join("");
}

function extendLicense(dev, months) {
  const base = Math.max(Date.now(), Number(dev.license_until) || 0);
  const d = new Date(base);
  d.setUTCMonth(d.getUTCMonth() + months);
  dev.license_until = d.getTime();
}

function publicOrder(o) {
  return {
    code: o.code, product: o.product, device_id: o.device_id || null, amount: o.amount,
    status: o.status, created: o.created, paid_at: o.paid_at || null,
  };
}

async function familyOrders(env, family) {
  return (await env.NLS_KV.get("famorders:" + family, "json")) || [];
}

async function familyCredits(env, family) {
  return (await env.NLS_KV.get("famcredit:" + family, "json")) || { pc: 0, phone: 0 };
}

function publicDevice(id, dev) {
  return {
    id,
    name: dev.name,
    status: dev.status,
    last_seen: dev.last_seen,
    requests: dev.requests,
    commands: dev.commands,
    has_totp: Boolean(dev.totp),
    policy: dev.policy || null,
    policy_version: dev.policy_version || 0,
    platform: platformOf(dev),
    license_until: dev.license_until || null,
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
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id) || typeof b.secret !== "string" || b.secret.length < 32) {
          return json({ error: "bad request" }, 400);
        }
        const existing = await getDevice(env, b.device_id);
        if (existing && existing.claimed !== false && !canSee(pa, existing)) {
          return json({ error: "may thuoc gia dinh khac" }, 403);
        }
        const dev = {
          family: pa.admin ? (existing ? existing.family : undefined) : pa.family,
          name: String(b.name || "May con").slice(0, 60),
          secret_hash: await sha256hex(b.secret),
          status: existing ? existing.status : null,
          last_seen: existing ? existing.last_seen : null,
          commands: existing ? existing.commands : [],
          requests: existing ? existing.requests : [],
          created: existing ? existing.created : Date.now(),
          totp: existing ? existing.totp : undefined,
          verify: existing ? existing.verify : undefined,
        };
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, device_id: b.device_id });
      }

      // Dien thoai cua con tu dang ky (khong can token phu huynh), roi xin ma ghep de app phu huynh quet.
      // Chi tao may moi, khong ghi de may da co; gioi han so lan moi gio theo dia chi IP.
      if (m === "POST" && p === "/api/device/enroll") {
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id) || typeof b.secret !== "string" || b.secret.length < 32) {
          return json({ error: "bad request" }, 400);
        }
        if (await overLimit(req, env, "enr", ENROLL_PER_HOUR)) return json({ error: "thu lai sau" }, 429);
        if (await getDevice(env, b.device_id)) return json({ error: "may da ton tai" }, 409);
        await putDevice(env, b.device_id, {
          name: String(b.name || "Dien thoai cua con").slice(0, 60),
          platform: "android",
          secret_hash: await sha256hex(b.secret),
          status: null, last_seen: null, commands: [], requests: [],
          created: Date.now(), claimed: false,
        });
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
        const out = { commands: dev.commands, linked: dev.claimed !== false };
        if (dev.policy) out.policy = dev.policy;
        if (dev.policy_version) out.policy_version = dev.policy_version;
        return json(out);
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
        const dev = await getDevice(env, rec.device_id);
        if (!dev) return json({ error: "khong tim thay may" }, 404);
        // App da co token: may vao gia dinh cua app. Chua co (lan dau, hoac mat dien thoai): gia dinh moi.
        // Ma QR chi hien trong phan phu huynh cua may con (can mat khau/PIN), nen nguoi quet la phu huynh.
        const caller = await parentAuth(req, env);
        const family = caller && !caller.admin ? caller.family : "fam-" + randomHex(12);
        dev.family = family;
        dev.claimed = true; // may tu dang ky: luu lau dai va dua vao danh sach
        await putDevice(env, rec.device_id, dev);
        if (!dev.totp) {
          dev.totp = base32Encode(crypto.getRandomValues(new Uint8Array(20)));
          await putDevice(env, rec.device_id, dev);
        }
        const profile = String((b && b.name) || "").trim().slice(0, 60);
        if (profile) {
          dev.name = profile;
          await putDevice(env, rec.device_id, dev);
        }
        const token = await issueParentToken(env, family);
        return json({ token, device_id: rec.device_id, totp: dev.totp, name: dev.name, family_new: !(caller && !caller.admin) });
      }

      // Phu huynh tao ma moi (8 so, dung 1 lan, 10 phut) de nguoi than vao cung gia dinh.
      if (m === "POST" && p === "/api/parent/invite") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        if (pa.admin) return json({ error: "token quan tri khong co gia dinh" }, 400);
        let code = newPairCode();
        while (await env.NLS_KV.get("inv:" + code)) code = newPairCode();
        await env.NLS_KV.put("inv:" + code, JSON.stringify({ family: pa.family, exp: Date.now() + INVITE_TTL_MS }),
          { expirationTtl: INVITE_TTL_MS / 1000 });
        return json({ code, expires_in: INVITE_TTL_MS / 1000 });
      }

      // Nguoi than nhap/quet ma moi: nhan token rieng trong cung gia dinh.
      if (m === "POST" && p === "/api/parent/join") {
        if (await overLimit(req, env, "join", 30)) return json({ error: "thu lai sau" }, 429);
        const b = await readJson(req);
        const code = String((b && b.code) || "").trim();
        if (!PAIR_CODE_RE.test(code)) return json({ error: "ma khong hop le" }, 400);
        const rec = await env.NLS_KV.get("inv:" + code, "json");
        if (!rec || Date.now() > rec.exp) return json({ error: "ma sai hoac da het han" }, 404);
        await env.NLS_KV.delete("inv:" + code);
        const token = await issueParentToken(env, rec.family);
        return json({ token });
      }

      // Phu huynh dong bo khoa TOTP cu cua may da ghep truoc ban nay (app giu khoa tu luc ghep QR).
      if (m === "POST" && p === "/api/parent/totp-sync") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        const totp = String((b && b.totp) || "").toUpperCase();
        if (!b || !DEVICE_ID_RE.test(b.device_id) || !B32_RE.test(totp)) {
          return json({ error: "bad request" }, 400);
        }
        const dev = await getDevice(env, b.device_id);
        if (!canSee(pa, dev)) return json({ error: "khong tim thay may" }, 404);
        dev.totp = totp;
        await putDevice(env, b.device_id, dev);
        return json({ ok: true });
      }

      // May con hoi relay: da co khoa TOTP chua (de biet co the xoa khoa cu tren may).
      if (m === "GET" && p === "/api/device/totp-status") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        return json({ has_totp: Boolean(auth.dev.totp) });
      }

      // May con lay ma khan cap hien tai (de dat mat khau Windows khi khoa khan cap).
      if (m === "GET" && p === "/api/device/emergency-code") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        if (!auth.dev.totp) return json({ error: "chua co khoa" }, 409);
        const now = Date.now();
        const code = await emergencyAt(auth.dev.totp, now);
        return json({ code, expires_in: EMERGENCY_WINDOW_S - (Math.floor(now / 1000) % EMERGENCY_WINDOW_S) });
      }

      // May con xin xac minh ma go cai dat. Co gioi han so lan thu sai.
      if (m === "POST" && p === "/api/device/verify-uninstall") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        if (!auth.dev.totp) return json({ ok: false, error: "chua co khoa" }, 409);
        const now = Date.now();
        const v = auth.dev.verify || { fails: 0, until: 0 };
        if (v.until > now) {
          return json({ ok: false, error: "thu lai sau", retry_after: Math.ceil((v.until - now) / 1000) }, 429);
        }
        const b = await readJson(req);
        const code = String((b && b.code) || "").trim();
        const ok = await verifyTotp(auth.dev.totp, code, now);
        if (ok) {
          auth.dev.verify = { fails: 0, until: 0 };
        } else {
          v.fails = (v.fails || 0) + 1;
          if (v.fails >= VERIFY_MAX_FAILS) {
            v.fails = 0;
            v.until = now + VERIFY_LOCK_MS;
          }
          auth.dev.verify = v;
        }
        await putDevice(env, auth.id, auth.dev);
        return ok ? json({ ok: true }) : json({ ok: false }, 403);
      }

      // May con xin them gio.
      if (m === "POST" && p === "/api/device/request") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        const { dev } = auth;
        // Dien thoai cua con vua cai ung dung moi: xin phu huynh duyet.
        if (b && b.type === "app") {
          const pkg = String(b.pkg || "");
          if (pkg.length > 200 || !PKG_RE.test(pkg)) return json({ error: "ten goi khong hop le" }, 400);
          const label = String(b.label || pkg).replace(/[<>]/g, "").slice(0, 80);
          if (!dev.requests.some((r) => r.type === "app" && r.pkg === pkg)) {
            dev.requests.push({ id: crypto.randomUUID(), type: "app", pkg, label, created: Date.now() });
            dev.requests = dev.requests.slice(-20);
            await putDevice(env, auth.id, dev);
          }
          return json({ ok: true, pending: dev.requests.length });
        }
        const minutes = Number(b && b.minutes);
        if (!Number.isInteger(minutes) || minutes < 1 || minutes > MAX_MINUTES) {
          return json({ error: "minutes phai la so nguyen 1-240" }, 400);
        }
        dev.requests.push({ id: crypto.randomUUID(), minutes, created: Date.now() });
        dev.requests = dev.requests.slice(-20);
        await putDevice(env, auth.id, dev);
        return json({ ok: true, pending: dev.requests.length });
      }

      // May con xin dat lai mat khau phu huynh: tao yeu cau cho phu huynh duyet tren dien thoai.
      // Chi giu mot yeu cau dang cho cho moi may.
      if (m === "POST" && p === "/api/device/reset-request") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const cur = await env.NLS_KV.get("reset:" + auth.id, "json");
        const now = Date.now();
        if (cur && cur.status === "pending" && now < cur.expires) {
          return json({ id: cur.id, expires_in: Math.ceil((cur.expires - now) / 1000) });
        }
        const id = randomHex(16);
        await env.NLS_KV.put("reset:" + auth.id, JSON.stringify({
          id, status: "pending", created: now, expires: now + RESET_TTL_MS,
        }));
        return json({ id, expires_in: RESET_TTL_MS / 1000 });
      }

      // May con hoi trang thai yeu cau: pending, approved, denied, expired hoac unknown.
      if (m === "GET" && p === "/api/device/reset-status") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const id = new URL(req.url).searchParams.get("id") || "";
        const rec = await env.NLS_KV.get("reset:" + auth.id, "json");
        if (!rec || rec.id !== id) return json({ status: "unknown" });
        if (rec.status === "pending" && Date.now() >= rec.expires) return json({ status: "expired" });
        return json({ status: rec.status });
      }

      // May con dung yeu cau da duyet mot lan (chong dung lai).
      if (m === "POST" && p === "/api/device/reset-consume") {
        const auth = await authDevice(req, env);
        if (!auth) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        const rec = await env.NLS_KV.get("reset:" + auth.id, "json");
        if (!rec || rec.id !== String((b && b.id) || "") || rec.status !== "approved") {
          return json({ ok: false }, 409);
        }
        await env.NLS_KV.delete("reset:" + auth.id);
        return json({ ok: true });
      }

      // Phu huynh xem cac yeu cau dat lai mat khau dang cho.
      if (m === "GET" && p === "/api/parent/reset-requests") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const now = Date.now();
        const requests = [];
        for (const id of await getDeviceIds(env)) {
          const rec = await env.NLS_KV.get("reset:" + id, "json");
          if (!rec || rec.status !== "pending" || now >= rec.expires) continue;
          const dev = await getDevice(env, id);
          if (!canSee(pa, dev)) continue;
          requests.push({
            device_id: id,
            device_name: dev ? dev.name : id,
            id: rec.id,
            expires_in: Math.ceil((rec.expires - now) / 1000),
          });
        }
        return json({ requests });
      }

      // Phu huynh duyet hoac tu choi yeu cau dat lai mat khau.
      if (m === "POST" && p === "/api/parent/reset-decide") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id)) return json({ error: "bad request" }, 400);
        if (!canSee(pa, await getDevice(env, b.device_id))) return json({ error: "khong tim thay may" }, 404);
        const rec = await env.NLS_KV.get("reset:" + b.device_id, "json");
        if (!rec || rec.id !== String(b.id || "") || rec.status !== "pending" || Date.now() >= rec.expires) {
          return json({ error: "yeu cau khong con hieu luc" }, 409);
        }
        rec.status = b.approve === true ? "approved" : "denied";
        await env.NLS_KV.put("reset:" + b.device_id, JSON.stringify(rec));
        return json({ ok: true, status: rec.status });
      }

      // Phu huynh xem danh sach may.
      if (m === "GET" && p === "/api/parent/devices") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const ids = await getDeviceIds(env);
        const devices = [];
        for (const id of ids) {
          const dev = await getDevice(env, id);
          if (canSee(pa, dev)) devices.push(publicDevice(id, dev));
        }
        return json({ devices });
      }

      // Phu huynh luu chinh sach cho mot may con (lam tu dien thoai).
      if (m === "POST" && p === "/api/parent/policy") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id)) return json({ error: "bad request" }, 400);
        let policy;
        try {
          policy = cleanPolicy(b.policy);
        } catch (err) {
          return json({ error: String(err.message) }, 400);
        }
        const dev = await getDevice(env, b.device_id);
        if (!canSee(pa, dev)) return json({ error: "khong tim thay may" }, 404);
        dev.policy = policy;
        dev.policy_version = Date.now();
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, policy_version: dev.policy_version });
      }

      // Phu huynh gui lenh: cong gio, khoa ngay, hoac tu choi yeu cau.
      if (m === "POST" && p === "/api/parent/command") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !DEVICE_ID_RE.test(b.device_id) || !PARENT_COMMANDS.has(b.type)) {
          return json({ error: "bad request" }, 400);
        }
        const dev = await getDevice(env, b.device_id);
        if (!canSee(pa, dev)) return json({ error: "khong tim thay may" }, 404);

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
        if (b.type === "allow_app" || b.type === "deny_app") {
          const pkg = String(b.pkg || "");
          if (pkg.length > 200 || !PKG_RE.test(pkg)) return json({ error: "ten goi khong hop le" }, 400);
          cmd.pkg = pkg;
        }
        dev.commands.push(cmd);
        dev.commands = dev.commands.slice(-50);
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, command: cmd });
      }

      // Bang gia (khong can dang nhap). Gia null = chua mo ban.
      if (m === "GET" && p === "/api/shop/catalog") {
        const products = Object.keys(PRODUCTS).map((id) => ({
          id, name: PRODUCTS[id].name, platform: PRODUCTS[id].platform, price: priceOf(env, id), months: licenseMonths(env),
        }));
        return json({ open: shopOpen(env), products });
      }

      // Phu huynh tao don mua ban quyen cho mot may cua gia dinh (hoac gan sau).
      if (m === "POST" && p === "/api/parent/order") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        if (pa.admin) return json({ error: "token quan tri khong mua duoc" }, 400);
        const b = await readJson(req);
        if (!b || !PRODUCTS[b.product]) return json({ error: "bad request" }, 400);
        if (b.agree !== true) return json({ error: "can dong y dieu khoan" }, 400);
        const buyerName = String(b.buyer_name || "").trim().slice(0, 80);
        const buyerPhone = String(b.buyer_phone || "").replace(/[^0-9+]/g, "");
        if (buyerName.length < 2 || !/^\+?[0-9]{9,12}$/.test(buyerPhone)) {
          return json({ error: "can ho ten va so dien thoai" }, 400);
        }
        const amount = priceOf(env, b.product);
        if (!shopOpen(env) || amount === null) return json({ error: "chua mo ban, gia se cap nhat sau" }, 409);
        let deviceId = null;
        if (b.device_id) {
          if (!DEVICE_ID_RE.test(b.device_id)) return json({ error: "bad request" }, 400);
          const dev = await getDevice(env, b.device_id);
          if (!canSee(pa, dev)) return json({ error: "khong tim thay may" }, 404);
          if (platformOf(dev) !== PRODUCTS[b.product].platform) return json({ error: "loai ban quyen khong hop voi may" }, 400);
          deviceId = b.device_id;
        }
        if (await overLimit(req, env, "ord", 20)) return json({ error: "thu lai sau" }, 429);
        let code = newOrderCode();
        while (await env.NLS_KV.get("order:" + code)) code = newOrderCode();
        const order = {
          code, family: pa.family, product: b.product, device_id: deviceId, amount, months: licenseMonths(env),
          status: "pending", created: Date.now(), buyer_name: buyerName, buyer_phone: buyerPhone,
        };
        await env.NLS_KV.put("order:" + code, JSON.stringify(order));
        const list = await familyOrders(env, pa.family);
        list.unshift(code);
        await env.NLS_KV.put("famorders:" + pa.family, JSON.stringify(list.slice(0, 50)));
        const q = new URLSearchParams({ acc: env.BANK_ACC, bank: env.BANK_NAME, amount: String(amount), des: code });
        return json({
          order: publicOrder(order), bank_acc: env.BANK_ACC, bank_name: env.BANK_NAME,
          account_name: env.ACCOUNT_NAME || "", transfer_content: code, qr_url: "https://qr.sepay.vn/img?" + q.toString(),
        });
      }

      // Phu huynh xem don hang, ban quyen chua gan.
      if (m === "GET" && p === "/api/parent/orders") {
        const pa = await parentAuth(req, env);
        if (!pa) return json({ error: "unauthorized" }, 401);
        if (pa.admin) return json({ orders: [], credits: { pc: 0, phone: 0 } });
        const orders = [];
        for (const code of await familyOrders(env, pa.family)) {
          const o = await env.NLS_KV.get("order:" + code, "json");
          if (o) orders.push(publicOrder(o));
        }
        return json({ orders, credits: await familyCredits(env, pa.family) });
      }

      // Gan mot ban quyen da mua (chua gan may) cho mot may cua gia dinh.
      if (m === "POST" && p === "/api/parent/assign-license") {
        const pa = await parentAuth(req, env);
        if (!pa || pa.admin) return json({ error: "unauthorized" }, 401);
        const b = await readJson(req);
        if (!b || !PRODUCTS[b.product] || !DEVICE_ID_RE.test(b.device_id)) return json({ error: "bad request" }, 400);
        const dev = await getDevice(env, b.device_id);
        if (!canSee(pa, dev)) return json({ error: "khong tim thay may" }, 404);
        if (platformOf(dev) !== PRODUCTS[b.product].platform) return json({ error: "loai ban quyen khong hop voi may" }, 400);
        const credits = await familyCredits(env, pa.family);
        if (!(credits[b.product] > 0)) return json({ error: "khong con ban quyen chua gan" }, 409);
        credits[b.product] -= 1;
        await env.NLS_KV.put("famcredit:" + pa.family, JSON.stringify(credits));
        extendLicense(dev, licenseMonths(env));
        await putDevice(env, b.device_id, dev);
        return json({ ok: true, license_until: dev.license_until });
      }

      // SePay bao co tien vao tai khoan. Chi nhan khi dung khoa SEPAY_API_KEY.
      if (m === "POST" && p === "/api/shop/sepay") {
        if (!env.SEPAY_API_KEY || req.headers.get("authorization") !== "Apikey " + env.SEPAY_API_KEY) {
          return json({ success: false, error: "unauthorized" }, 401);
        }
        const b = await readJson(req);
        if (!b || b.transferType !== "in") return json({ success: true, note: "bo qua" });
        const txId = String(b.id || "");
        if (txId && (await env.NLS_KV.get("sepay:" + txId))) return json({ success: true, note: "da xu ly" });
        const match = String(b.content || b.description || "").toUpperCase().replace(/[^A-Z0-9]/g, "").match(ORDER_RE);
        if (!match) return json({ success: true, note: "khong co ma don" });
        const order = await env.NLS_KV.get("order:" + match[0], "json");
        if (!order) return json({ success: true, note: "khong tim thay don" });
        if (txId) await env.NLS_KV.put("sepay:" + txId, match[0], { expirationTtl: 90 * 24 * 3600 });
        if (order.status === "paid") return json({ success: true, note: "don da thanh toan" });
        if (Number(b.transferAmount) < order.amount) {
          order.status = "underpaid";
          order.received = Number(b.transferAmount) || 0;
          await env.NLS_KV.put("order:" + order.code, JSON.stringify(order));
          return json({ success: true, note: "thieu tien" });
        }
        order.status = "paid";
        order.paid_at = Date.now();
        const dev = order.device_id ? await getDevice(env, order.device_id) : null;
        if (dev && familyOf(dev) === order.family) {
          extendLicense(dev, order.months || licenseMonths(env));
          await putDevice(env, order.device_id, dev);
          order.license_until = dev.license_until;
        } else {
          const credits = await familyCredits(env, order.family);
          credits[order.product] = (credits[order.product] || 0) + 1;
          await env.NLS_KV.put("famcredit:" + order.family, JSON.stringify(credits));
        }
        await env.NLS_KV.put("order:" + order.code, JSON.stringify(order));
        return json({ success: true });
      }

      return json({ error: "not found" }, 404);
    } catch (err) {
      return json({ error: "loi may chu", detail: String(err && err.message) }, 500);
    }
  },
};
