// Chay: node --test cloudflare/test/
import { test } from "node:test";
import assert from "node:assert/strict";
import worker from "../src/worker.js";
import { makeEnv } from "./local-server.mjs";

const PARENT = "parent-secret";
const DEV = "dev-0123456789ab";
const SECRET = "s".repeat(43);

async function call(env, method, path, { token, device, secret, body } = {}) {
  const headers = { "content-type": "application/json" };
  if (token) headers.authorization = "Bearer " + token;
  if (device) headers["x-device-id"] = device;
  if (secret) headers.authorization = "Bearer " + secret;
  const req = new Request("https://relay.test" + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const res = await worker.fetch(req, env);
  return { status: res.status, data: await res.json().catch(() => null) };
}

async function setup() {
  const env = makeEnv(PARENT);
  const r = await call(env, "POST", "/api/device/register", {
    token: PARENT, body: { device_id: DEV, secret: SECRET, name: "May Nam" },
  });
  assert.equal(r.status, 200);
  return env;
}

test("register yeu cau token phu huynh", async () => {
  const env = makeEnv(PARENT);
  const r = await call(env, "POST", "/api/device/register", {
    token: "sai", body: { device_id: DEV, secret: SECRET },
  });
  assert.equal(r.status, 401);
});

test("register tu choi device_id va secret khong hop le", async () => {
  const env = makeEnv(PARENT);
  let r = await call(env, "POST", "/api/device/register", { token: PARENT, body: { device_id: "abc", secret: SECRET } });
  assert.equal(r.status, 400);
  r = await call(env, "POST", "/api/device/register", { token: PARENT, body: { device_id: DEV, secret: "ngan" } });
  assert.equal(r.status, 400);
});

test("sync can secret dung", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/device/sync", { device: DEV, secret: "wrong".padEnd(43, "x"), body: {} });
  assert.equal(r.status, 401);
  const ok = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: { status: { date: "2026-11-04", used_minutes: 30, limit_minutes: 120, state: "ok" } } });
  assert.equal(ok.status, 200);
  assert.deepEqual(ok.data.commands, []);
});

test("xin gio -> phu huynh duyet -> may con nhan lenh -> ack thi lenh bien mat", async () => {
  const env = await setup();
  let r = await call(env, "POST", "/api/device/request", { device: DEV, secret: SECRET, body: { minutes: 15 } });
  assert.equal(r.status, 200);

  let list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  const req = list.data.devices[0].requests[0];
  assert.equal(req.minutes, 15);

  r = await call(env, "POST", "/api/parent/command", {
    token: PARENT, body: { device_id: DEV, type: "grant_minutes", minutes: 15, request_id: req.id },
  });
  assert.equal(r.status, 200);

  list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(list.data.devices[0].requests.length, 0, "yeu cau da duoc xu ly");

  let sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(sync.data.commands.length, 1);
  assert.equal(sync.data.commands[0].type, "grant_minutes");
  const cmdId = sync.data.commands[0].id;

  sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: { acks: [cmdId] } });
  assert.equal(sync.data.commands.length, 0, "lenh da ack phai bien mat");
});

test("tu choi yeu cau khong tao lenh", async () => {
  const env = await setup();
  await call(env, "POST", "/api/device/request", { device: DEV, secret: SECRET, body: { minutes: 60 } });
  const list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  const id = list.data.devices[0].requests[0].id;
  await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "deny_request", request_id: id } });
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(sync.data.commands.length, 0);
});

test("khoa ngay gui lenh lock_now", async () => {
  const env = await setup();
  await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "lock_now" } });
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(sync.data.commands[0].type, "lock_now");
});

test("cong gio ngoai khoang 1-240 bi tu choi", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "grant_minutes", minutes: 9999 } });
  assert.equal(r.status, 400);
});

test("loai lenh la bi tu choi", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "wipe_disk" } });
  assert.equal(r.status, 400);
});

test("trang chu tra ve HTML", async () => {
  const env = makeEnv(PARENT);
  const res = await worker.fetch(new Request("https://relay.test/"), env);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/html/);
});

test("snapshot duoc lam sach va gioi han, parent doc duoc", async () => {
  const env = await setup();
  const big = Array.from({ length: 50 }, (_, i) => ({ name: "app" + i + "x".repeat(300), minutes: i }));
  const ok = await call(env, "POST", "/api/device/sync", {
    device: DEV, secret: SECRET,
    body: { status: {
      date: "2026-11-27", used_minutes: 40, limit_minutes: 120, state: "ok",
      snapshot: {
        top_apps: big,
        dns_hits: [{ host: "bet365.com", count: 3, first: "09:00", last: "09:30" }],
        game_quota: { limit_minutes: 60, used_minutes: 12.5 },
        games: [{ name: "Roblox", source: "installed" }],
        extra_field: "bo qua",
      },
    } },
  });
  assert.equal(ok.status, 200);
  const list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  const snap = list.data.devices[0].status.snapshot;
  assert.equal(snap.top_apps.length, 10);
  assert.ok(snap.top_apps[0].name.length <= 120);
  assert.equal(snap.dns_hits[0].host, "bet365.com");
  assert.equal(snap.game_quota.used_minutes, 12.5);
  assert.equal(snap.games[0].name, "Roblox");
  assert.equal(snap.extra_field, undefined);
});

test("vi tri tu dien thoai cua con duoc lam sach, sai thi bo", async () => {
  const env = await setup();
  const send = (location) => call(env, "POST", "/api/device/sync", {
    device: DEV, secret: SECRET,
    body: { status: { date: "2026-12-24", state: "ok", snapshot: { location, platform: "android" } } },
  });
  await send({ lat: 18.6796123, lng: 105.6813456, acc: 23.4, at: "08:15 24/12", extra: 1 });
  let list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  let snap = list.data.devices[0].status.snapshot;
  assert.deepEqual(snap.location, { lat: 18.67961, lng: 105.68135, acc: 23, at: "08:15 24/12" });
  assert.equal(snap.platform, "android");
  await send({ lat: 999, lng: 1 });
  list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(list.data.devices[0].status.snapshot.location, null);
});

test("ghep QR: may con tao ma, app doi ma lay token rieng, ma dung mot lan", async () => {
  const env = await setup();
  const pc = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: SECRET });
  assert.equal(pc.status, 200);
  assert.match(pc.data.code, /^[0-9]{8}$/);

  const pair = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code } });
  assert.equal(pair.status, 200);
  assert.ok(pair.data.token.length >= 64);
  assert.equal(pair.data.device_id, DEV);

  const list = await call(env, "GET", "/api/parent/devices", { token: pair.data.token });
  assert.equal(list.status, 200);

  const again = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code } });
  assert.equal(again.status, 404);
});

test("ghep QR: ma sai hoac het han bi tu choi", async () => {
  const env = await setup();
  const bad = await call(env, "POST", "/api/parent/pair", { body: { code: "12345678" } });
  assert.equal(bad.status, 404);
  const malformed = await call(env, "POST", "/api/parent/pair", { body: { code: "abc" } });
  assert.equal(malformed.status, 400);

  const pc = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: SECRET });
  const rec = await env.NLS_KV.get("pair:" + pc.data.code, "json");
  await env.NLS_KV.put("pair:" + pc.data.code, JSON.stringify({ ...rec, exp: Date.now() - 1 }));
  const expired = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code } });
  assert.equal(expired.status, 404);
});

test("ghep QR: token rieng gui dung cho cac lenh phu huynh, token sai bi tu choi", async () => {
  const env = await setup();
  const pc = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: SECRET });
  const pair = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code } });
  const cmd = await call(env, "POST", "/api/parent/command", {
    token: pair.data.token, body: { device_id: DEV, type: "lock_now" },
  });
  assert.equal(cmd.status, 200);
  const fake = await call(env, "GET", "/api/parent/devices", { token: "khong-co" });
  assert.equal(fake.status, 401);
});

test("ma ghep chi may con xac thuc moi tao duoc", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: "x".repeat(43) });
  assert.equal(r.status, 401);
});

test("lenh khan cap emergency_lock va emergency_unlock duoc chap nhan", async () => {
  const env = await setup();
  for (const type of ["emergency_lock", "emergency_unlock"]) {
    const r = await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type } });
    assert.equal(r.status, 200, type);
  }
});

// ---- Khoa TOTP tren relay (may con khong giu khoa) ----
import { createHmac } from "node:crypto";

const B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
function b32decode(s) {
  let bits = 0, value = 0; const out = [];
  for (const ch of s.toUpperCase()) {
    value = ((value << 5) | B32.indexOf(ch)) & 0xffff; bits += 5;
    if (bits >= 8) { bits -= 8; out.push((value >>> bits) & 0xff); value &= (1 << bits) - 1; }
  }
  return Buffer.from(out);
}
function nodeHotp(secret, counter, digits) {
  const buf = Buffer.alloc(8); buf.writeBigUInt64BE(BigInt(counter));
  const h = createHmac("sha1", b32decode(secret)).update(buf).digest();
  const off = h[h.length - 1] & 0xf;
  const bin = ((h[off] & 0x7f) << 24) | (h[off + 1] << 16) | (h[off + 2] << 8) | h[off + 3];
  return String(bin % 10 ** digits).padStart(digits, "0");
}
function nowTotp(secret, drift = 0) {
  return nodeHotp(secret, Math.floor(Date.now() / 1000 / 30) + drift, 6);
}

async function pairedEnv() {
  const env = await setup();
  const pc = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: SECRET });
  const pair = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code } });
  return { env, token: pair.data.token, totp: pair.data.totp };
}

test("ghep QR: relay tao khoa TOTP, tra cho app; may con khong nhan duoc khoa", async () => {
  const { env, totp } = await pairedEnv();
  assert.match(totp, /^[A-Z2-7]{16,}$/);
  const st = await call(env, "GET", "/api/device/totp-status", { device: DEV, secret: SECRET });
  assert.deepEqual(st.data, { has_totp: true });
  const list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(list.data.devices[0].has_totp, true);
  assert.equal(JSON.stringify(list.data).includes(totp), false);
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(JSON.stringify(sync.data).includes(totp), false);
});

test("ma khan cap 8 so lay tu relay khop voi ma tinh tren app", async () => {
  const { env, totp } = await pairedEnv();
  const r = await call(env, "GET", "/api/device/emergency-code", { device: DEV, secret: SECRET });
  assert.equal(r.status, 200);
  assert.match(r.data.code, /^[0-9]{8}$/);
  const expect = nodeHotp(totp, Math.floor(Date.now() / 1000 / 300), 8);
  assert.equal(r.data.code, expect);
  assert.ok(r.data.expires_in >= 1 && r.data.expires_in <= 300);
});

test("xac minh go cai dat: dung ma duoc, sai 5 lan thi bi khoa 10 phut", async () => {
  const { env, totp } = await pairedEnv();
  const good = await call(env, "POST", "/api/device/verify-uninstall", { device: DEV, secret: SECRET, body: { code: nowTotp(totp) } });
  assert.equal(good.status, 200);
  for (let i = 0; i < 5; i++) {
    const bad = await call(env, "POST", "/api/device/verify-uninstall", { device: DEV, secret: SECRET, body: { code: "000000" } });
    assert.equal(bad.status, 403);
  }
  const locked = await call(env, "POST", "/api/device/verify-uninstall", { device: DEV, secret: SECRET, body: { code: nowTotp(totp) } });
  assert.equal(locked.status, 429);
  assert.ok(locked.data.retry_after > 0);
});

test("dong bo khoa cu tu app: chi phu huynh moi gui duoc", async () => {
  const env = await setup();
  const totp = "JBSWY3DPEHPK3PXP";
  const denied = await call(env, "POST", "/api/parent/totp-sync", { device: DEV, secret: SECRET, body: { device_id: DEV, totp } });
  assert.equal(denied.status, 401);
  const ok = await call(env, "POST", "/api/parent/totp-sync", { token: PARENT, body: { device_id: DEV, totp } });
  assert.equal(ok.status, 200);
  const st = await call(env, "GET", "/api/device/totp-status", { device: DEV, secret: SECRET });
  assert.equal(st.data.has_totp, true);
});

test("dat lai mat khau: yeu cau, phu huynh duyet, may nhan va dung mot lan", async () => {
  const env = await setup();
  const req = await call(env, "POST", "/api/device/reset-request", { device: DEV, secret: SECRET });
  assert.equal(req.status, 200);
  const id = req.data.id;
  // Mot yeu cau dang cho thi tra ve cung ma.
  const again = await call(env, "POST", "/api/device/reset-request", { device: DEV, secret: SECRET });
  assert.equal(again.data.id, id);

  let list = await call(env, "GET", "/api/parent/reset-requests", { token: PARENT });
  assert.equal(list.data.requests.length, 1);
  assert.equal(list.data.requests[0].device_name, "May Nam");

  let st = await call(env, "GET", "/api/device/reset-status?id=" + id, { device: DEV, secret: SECRET });
  assert.equal(st.data.status, "pending");

  // Consume truoc khi duoc duyet: tu choi.
  let c = await call(env, "POST", "/api/device/reset-consume", { device: DEV, secret: SECRET, body: { id } });
  assert.equal(c.status, 409);

  const d = await call(env, "POST", "/api/parent/reset-decide", { token: PARENT, body: { device_id: DEV, id, approve: true } });
  assert.equal(d.data.status, "approved");
  st = await call(env, "GET", "/api/device/reset-status?id=" + id, { device: DEV, secret: SECRET });
  assert.equal(st.data.status, "approved");

  c = await call(env, "POST", "/api/device/reset-consume", { device: DEV, secret: SECRET, body: { id } });
  assert.equal(c.status, 200);
  c = await call(env, "POST", "/api/device/reset-consume", { device: DEV, secret: SECRET, body: { id } });
  assert.equal(c.status, 409, "khong dung lai duoc");
});

test("dat lai mat khau: tu choi va id sai", async () => {
  const env = await setup();
  const req = await call(env, "POST", "/api/device/reset-request", { device: DEV, secret: SECRET });
  const id = req.data.id;
  const bad = await call(env, "POST", "/api/parent/reset-decide", { token: PARENT, body: { device_id: DEV, id: "x", approve: true } });
  assert.equal(bad.status, 409);
  const deny = await call(env, "POST", "/api/parent/reset-decide", { token: PARENT, body: { device_id: DEV, id, approve: false } });
  assert.equal(deny.data.status, "denied");
  const st = await call(env, "GET", "/api/device/reset-status?id=" + id, { device: DEV, secret: SECRET });
  assert.equal(st.data.status, "denied");
  const unknown = await call(env, "GET", "/api/device/reset-status?id=abc", { device: DEV, secret: SECRET });
  assert.equal(unknown.data.status, "unknown");
});

test("dat lai mat khau: can dung quyen", async () => {
  const env = await setup();
  assert.equal((await call(env, "POST", "/api/device/reset-request", { device: DEV, secret: "sai" })).status, 401);
  assert.equal((await call(env, "GET", "/api/parent/reset-requests", { token: "sai" })).status, 401);
  assert.equal((await call(env, "POST", "/api/parent/reset-decide", { token: "sai", body: {} })).status, 401);
});

test("lenh scan_games duoc phu huynh gui va xep hang cho may con", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "scan_games" } });
  assert.equal(r.status, 200);
});

test("chinh sach: phu huynh luu, may con nhan qua sync, dat ten ho so khi ghep", async () => {
  const env = await setup();
  // Phu huynh tao ma ghep tu may con, quet bang dien thoai va dat ten ho so.
  const code = await call(env, "POST", "/api/device/pair-code", { device: DEV, secret: SECRET, body: {} });
  assert.equal(code.status, 200);
  const paired = await call(env, "POST", "/api/parent/pair", { body: { code: code.data.code, name: "Bảo" } });
  assert.equal(paired.status, 200);
  assert.equal(paired.data.name, "Bảo");
  const token = paired.data.token;

  const saved = await call(env, "POST", "/api/parent/policy", {
    token, body: { device_id: DEV, policy: { daily_limit_minutes: 90, start: "08:00", end: "20:30", blocked_games: ["Minecraft", "minecraft", " Roblox "] } },
  });
  assert.equal(saved.status, 200);

  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(sync.data.policy.daily_limit_minutes, 90);
  assert.equal(sync.data.policy.start, "08:00");
  assert.deepEqual(sync.data.policy.blocked_games, ["Minecraft", "Roblox"]);
  assert.equal(sync.data.policy.block_youtube, true);
  assert.ok(sync.data.policy_version > 0);
});

test("chinh sach: gia tri khong hop le bi tu choi", async () => {
  const env = await setup();
  const bad = [
    { daily_limit_minutes: -1 },
    { daily_limit_minutes: 9999 },
    { start: "25:00" },
    { blocked_games: "Minecraft" },
    { blocked_games: Array.from({ length: 301 }, (_, i) => "g" + i) },
  ];
  for (const policy of bad) {
    const r = await call(env, "POST", "/api/parent/policy", { token: PARENT, body: { device_id: DEV, policy } });
    assert.equal(r.status, 400, JSON.stringify(policy));
  }
});

test("chinh sach: may con khong gui duoc, va khong co token thi bi tu choi", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/parent/policy", { body: { device_id: DEV, policy: {} } });
  assert.equal(r.status, 401);
  const fake = await call(env, "POST", "/api/parent/policy", { device: DEV, secret: SECRET, body: { device_id: DEV, policy: {} } });
  assert.equal(fake.status, 401);
});

test("chinh sach: chan trang web va ung dung; ten sai bi tu choi", async () => {
  const env = await setup();
  const ok = await call(env, "POST", "/api/parent/policy", {
    token: PARENT, body: { device_id: DEV, policy: { blocked_sites: ["Facebook.com", "facebook.com"], blocked_apps: ["Minecraft.Launcher.exe", "roblox player.exe"] } },
  });
  assert.equal(ok.status, 200);
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.deepEqual(sync.data.policy.blocked_sites, ["facebook.com"]);
  assert.deepEqual(sync.data.policy.blocked_apps, ["Minecraft.Launcher.exe", "roblox player.exe"]);
  for (const policy of [
    { blocked_sites: ["khong dau cham"] },
    { blocked_sites: ["a b.com"] },
    { blocked_apps: ["explorer"] },
    { blocked_apps: ["../evil.exe"] },
  ]) {
    const r = await call(env, "POST", "/api/parent/policy", { token: PARENT, body: { device_id: DEV, policy } });
    assert.equal(r.status, 400, JSON.stringify(policy));
  }
});

test("dien thoai cua con tu dang ky, phu huynh quet QR nhan may, khong can may tinh", async () => {
  const env = makeEnv(PARENT);
  const PHONE = "dev-aaaaaaaaaaaa";
  const PSEC = "p".repeat(64);
  const e = await call(env, "POST", "/api/device/enroll", { body: { device_id: PHONE, secret: PSEC, name: "DT cua Bao" } });
  assert.equal(e.status, 200);
  assert.ok(env.NLS_KV.ttl.get("dev:" + PHONE) > 0, "may chua nhan phai tu het han");
  const s1 = await call(env, "POST", "/api/device/sync", { device: PHONE, secret: PSEC, body: {} });
  assert.equal(s1.status, 200);
  assert.equal(s1.data.linked, false);
  const pc = await call(env, "POST", "/api/device/pair-code", { device: PHONE, secret: PSEC });
  assert.equal(pc.status, 200);
  // Truoc khi nhan: may khong hien trong danh sach cua phu huynh nao.
  const before = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(before.data.devices.length, 0);
  const pair = await call(env, "POST", "/api/parent/pair", { body: { code: pc.data.code, name: "Bao" } });
  assert.equal(pair.status, 200);
  assert.ok(pair.data.token);
  assert.equal(env.NLS_KV.ttl.get("dev:" + PHONE), undefined, "may da nhan khong het han");
  const after = await call(env, "GET", "/api/parent/devices", { token: pair.data.token });
  assert.deepEqual(after.data.devices.map((d) => d.id), [PHONE]);
  const s2 = await call(env, "POST", "/api/device/sync", { device: PHONE, secret: PSEC, body: {} });
  assert.equal(s2.data.linked, true);
});

test("tu dang ky: khong ghi de may da co, kiem tra dau vao, gioi han moi gio", async () => {
  const env = await setup();
  const dup = await call(env, "POST", "/api/device/enroll", { body: { device_id: DEV, secret: "x".repeat(40) } });
  assert.equal(dup.status, 409);
  const bad = await call(env, "POST", "/api/device/enroll", { body: { device_id: "abc", secret: "x".repeat(40) } });
  assert.equal(bad.status, 400);
  let last = 0;
  for (let i = 0; i < 25; i++) {
    const id = "dev-" + String(i).padStart(12, "0");
    last = (await call(env, "POST", "/api/device/enroll", { body: { device_id: id, secret: "y".repeat(40) } })).status;
  }
  assert.equal(last, 429);
  // May cu (dang ky boi phu huynh) van bao da lien ket.
  const s = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(s.data.linked, true);
});

// ---- Gia dinh: moi phu huynh chi thay may cua minh ----
async function enrollAndCode(env, id, secret) {
  await call(env, "POST", "/api/device/enroll", { body: { device_id: id, secret } });
  const pc = await call(env, "POST", "/api/device/pair-code", { device: id, secret });
  return pc.data.code;
}

test("hai gia dinh khong thay may cua nhau, token chung van thay het", async () => {
  const env = makeEnv(PARENT);
  const A = "dev-aaaaaaaaaaa1", B = "dev-bbbbbbbbbbb1", SA = "a".repeat(40), SB = "b".repeat(40);
  const pa = await call(env, "POST", "/api/parent/pair", { body: { code: await enrollAndCode(env, A, SA) } });
  const pb = await call(env, "POST", "/api/parent/pair", { body: { code: await enrollAndCode(env, B, SB) } });
  assert.equal(pa.data.family_new, true);
  const la = await call(env, "GET", "/api/parent/devices", { token: pa.data.token });
  const lb = await call(env, "GET", "/api/parent/devices", { token: pb.data.token });
  assert.deepEqual(la.data.devices.map((d) => d.id), [A]);
  assert.deepEqual(lb.data.devices.map((d) => d.id), [B]);
  // Gia dinh A khong ra lenh, dat chinh sach hay dang ky de len may cua B duoc.
  assert.equal((await call(env, "POST", "/api/parent/command", { token: pa.data.token, body: { device_id: B, type: "lock_now" } })).status, 404);
  assert.equal((await call(env, "POST", "/api/parent/policy", { token: pa.data.token, body: { device_id: B, policy: {} } })).status, 404);
  assert.equal((await call(env, "POST", "/api/device/register", { token: pa.data.token, body: { device_id: B, secret: "x".repeat(40) } })).status, 403);
  const all = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(all.data.devices.length, 2);
});

test("app da co token quet them may: may vao cung gia dinh; moi nguoi than bang ma", async () => {
  const env = makeEnv(PARENT);
  const A = "dev-aaaaaaaaaaa2", C = "dev-ccccccccccc2", S = "s".repeat(40);
  const first = await call(env, "POST", "/api/parent/pair", { body: { code: await enrollAndCode(env, A, S) } });
  const second = await call(env, "POST", "/api/parent/pair", { token: first.data.token, body: { code: await enrollAndCode(env, C, S) } });
  assert.equal(second.data.family_new, false);
  const l = await call(env, "GET", "/api/parent/devices", { token: second.data.token });
  assert.deepEqual(l.data.devices.map((d) => d.id).sort(), [A, C]);
  const inv = await call(env, "POST", "/api/parent/invite", { token: first.data.token });
  assert.equal(inv.status, 200);
  const join = await call(env, "POST", "/api/parent/join", { body: { code: inv.data.code } });
  assert.equal(join.status, 200);
  const lm = await call(env, "GET", "/api/parent/devices", { token: join.data.token });
  assert.equal(lm.data.devices.length, 2);
  // Ma moi dung mot lan.
  assert.equal((await call(env, "POST", "/api/parent/join", { body: { code: inv.data.code } })).status, 404);
  // Token quan tri khong tao ma moi.
  assert.equal((await call(env, "POST", "/api/parent/invite", { token: PARENT })).status, 400);
});

test("token cu (khong co gia dinh) van thay may cu chua co gia dinh", async () => {
  const env = await setup(); // may DEV dang ky bang token chung, chua co gia dinh
  await env.NLS_KV.put("ptok:" + (await sha(OLD)), JSON.stringify({ created: 1 }));
  const l = await call(env, "GET", "/api/parent/devices", { token: OLD });
  assert.deepEqual(l.data.devices.map((d) => d.id), [DEV]);
});

const OLD = "old-token-truoc-1-5";
async function sha(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// ---- Chinh sach: chan theo ten va nhom ----
test("chinh sach nhan ten game tu nhap va cac nhom chan", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/parent/policy", {
    token: PARENT, body: { device_id: DEV, policy: { blocked_names: ["Tài Xỉu", "tài xỉu", " Sunwin "], block_social: true, safe_search: false } },
  });
  assert.equal(r.status, 200);
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.deepEqual(sync.data.policy.blocked_names, ["Tài Xỉu", "Sunwin"]);
  assert.equal(sync.data.policy.block_social, true);
  assert.equal(sync.data.policy.safe_search, false);
  assert.equal(sync.data.policy.block_adult, true);
  const bad = await call(env, "POST", "/api/parent/policy", { token: PARENT, body: { device_id: DEV, policy: { blocked_names: ["x"] } } });
  assert.equal(bad.status, 400);
});

// ---- Mua ban quyen ----
async function family(env) {
  const A = "dev-5a0aaaaaaaa1", S = "z".repeat(40);
  const pa = await call(env, "POST", "/api/parent/pair", { body: { code: await enrollAndCode(env, A, S) } });
  return { token: pa.data.token, phone: A };
}
const buyer = { buyer_name: "Nguyen Van A", buyer_phone: "0900000000", agree: true };

test("chua dat gia thi bao chua mo ban", async () => {
  const env = makeEnv(PARENT);
  const cat = await call(env, "GET", "/api/shop/catalog");
  assert.equal(cat.data.open, false);
  assert.equal(cat.data.products.find((x) => x.id === "pc").price, null);
  const { token } = await family(env);
  const r = await call(env, "POST", "/api/parent/order", { token, body: { product: "pc", ...buyer } });
  assert.equal(r.status, 409);
});

test("mua cho dien thoai: SePay bao co thi gia han ban quyen; trung giao dich khong cong hai lan", async () => {
  const env = Object.assign(makeEnv(PARENT), { PRICE_PC: "300.000", PRICE_PHONE: "200000", BANK_ACC: "0001", BANK_NAME: "MBBank", SEPAY_API_KEY: "k" });
  const { token, phone } = await family(env);
  // Sai loai may (ban quyen may tinh cho dien thoai) bi tu choi.
  assert.equal((await call(env, "POST", "/api/parent/order", { token, body: { product: "pc", device_id: phone, ...buyer } })).status, 400);
  assert.equal((await call(env, "POST", "/api/parent/order", { token, body: { product: "phone", device_id: phone, buyer_name: "A" } })).status, 400);
  const o = await call(env, "POST", "/api/parent/order", { token, body: { product: "phone", device_id: phone, ...buyer } });
  assert.equal(o.status, 200);
  assert.equal(o.data.order.amount, 200000);
  assert.match(o.data.qr_url, /qr\.sepay\.vn/);
  const code = o.data.order.code;
  const hook = (id, amount, key = "k") => new Request("https://relay.test/api/shop/sepay", {
    method: "POST", headers: { "content-type": "application/json", authorization: "Apikey " + key },
    body: JSON.stringify({ id, transferType: "in", transferAmount: amount, content: "CK " + code.toLowerCase() + " thanh toan" }),
  });
  const { default: worker } = await import("../src/worker.js");
  assert.equal((await worker.fetch(hook(1, 200000, "sai"), env)).status, 401);
  assert.equal((await worker.fetch(hook(1, 200000), env)).status, 200);
  await worker.fetch(hook(1, 200000), env);
  const list = await call(env, "GET", "/api/parent/devices", { token });
  const until = list.data.devices[0].license_until;
  assert.ok(until > Date.now() + 360 * 24 * 3600 * 1000 && until < Date.now() + 370 * 24 * 3600 * 1000);
  const orders = await call(env, "GET", "/api/parent/orders", { token });
  assert.equal(orders.data.orders[0].status, "paid");
});

test("mua chua gan may thanh ban quyen cho, gan sau duoc; gia dinh khac khong xem duoc don", async () => {
  const env = Object.assign(makeEnv(PARENT), { PRICE_PHONE: "200000", BANK_ACC: "0001", BANK_NAME: "MBBank", SEPAY_API_KEY: "k" });
  const { token, phone } = await family(env);
  const o = await call(env, "POST", "/api/parent/order", { token, body: { product: "phone", ...buyer } });
  const { default: worker } = await import("../src/worker.js");
  await worker.fetch(new Request("https://relay.test/api/shop/sepay", {
    method: "POST", headers: { "content-type": "application/json", authorization: "Apikey k" },
    body: JSON.stringify({ id: 9, transferType: "in", transferAmount: 200000, content: o.data.order.code }),
  }), env);
  const before = await call(env, "GET", "/api/parent/orders", { token });
  assert.equal(before.data.credits.phone, 1);
  const g = await call(env, "POST", "/api/parent/assign-license", { token, body: { product: "phone", device_id: phone } });
  assert.equal(g.status, 200);
  assert.equal((await call(env, "POST", "/api/parent/assign-license", { token, body: { product: "phone", device_id: phone } })).status, 409);
  const other = await call(env, "POST", "/api/parent/pair", { body: { code: await enrollAndCode(env, "dev-5b0bbbbbbbb1", "y".repeat(40)) } });
  const ol = await call(env, "GET", "/api/parent/orders", { token: other.data.token });
  assert.equal(ol.data.orders.length, 0);
});

// ---- Duyet ung dung moi cai tren dien thoai cua con ----
test("ung dung moi cai: may con xin duyet, phu huynh cho phep thanh lenh allow_app", async () => {
  const env = await setup();
  const r = await call(env, "POST", "/api/device/request", { device: DEV, secret: SECRET, body: { type: "app", pkg: "com.vng.game", label: "Game <b>X</b>" } });
  assert.equal(r.status, 200);
  await call(env, "POST", "/api/device/request", { device: DEV, secret: SECRET, body: { type: "app", pkg: "com.vng.game", label: "Game X" } });
  assert.equal((await call(env, "POST", "/api/device/request", { device: DEV, secret: SECRET, body: { type: "app", pkg: "khong hop le" } })).status, 400);
  const list = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  const reqs = list.data.devices[0].requests;
  assert.equal(reqs.length, 1);
  assert.equal(reqs[0].label, "Game bX/b");
  const c = await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "allow_app", pkg: "com.vng.game", request_id: reqs[0].id } });
  assert.equal(c.status, 200);
  assert.equal(c.data.command.pkg, "com.vng.game");
  const after = await call(env, "GET", "/api/parent/devices", { token: PARENT });
  assert.equal(after.data.devices[0].requests.length, 0);
  assert.equal((await call(env, "POST", "/api/parent/command", { token: PARENT, body: { device_id: DEV, type: "deny_app" } })).status, 400);
  const sync = await call(env, "POST", "/api/device/sync", { device: DEV, secret: SECRET, body: {} });
  assert.equal(sync.data.policy === null || sync.data.policy === undefined || sync.data.policy.approve_new_apps !== false, true);
});
