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
