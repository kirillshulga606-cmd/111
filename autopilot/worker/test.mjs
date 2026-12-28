// Локальная проверка воркера с поддельными KV, TikTok и Telegram: node test.mjs
import w, { Ticker } from "./worker.js";
const store = new Map();
const DB = { async get(k, t) { const v = store.get(k); return v === undefined ? null : v; }, async put(k, v) { store.set(k, v); }, async delete(k) { store.delete(k); },
  async list({ prefix }) { return { keys: [...store.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true }; } };
const calls = [];
globalThis.fetch = async (u, o = {}) => { calls.push([String(u), o.body]);
  if (String(u).endsWith("/getMe")) return new Response(JSON.stringify({ ok: true, result: { username: "ap_test_bot" } }));
  if (String(u).endsWith("/getUpdates")) { const code = JSON.parse(store.get("ap:bot")).code; return new Response(JSON.stringify({ ok: true, result: [{ message: { text: "/start " + code, chat: { id: 777 } } }] })); }
  if (String(u).includes("/v2/post/publish/content/init/")) return new Response(JSON.stringify({ data: { publish_id: "p1" }, error: { code: "ok" } }));
  return new Response(JSON.stringify({ ok: true })); };
const env = { DB, AP_SECRET: "s", BOT_TOKEN: "b", TT_CLIENT_KEY: "k", TT_CLIENT_SECRET: "c", PUBLIC_ORIGIN: "https://ap.example.workers.dev" };
store.set("admin:chat", "42"); store.set("ap:mode", "tiktok");
store.set("ap:tt:token", JSON.stringify({ access_token: "A", refresh_token: "R", expires_at: Date.now() / 1000 + 9999 }));
const req = (path, init) => w.fetch(new Request("https://ap.example.workers.dev" + path, init), env);
let ok = 0, fail = 0; const t = (c, m) => (c ? ok++ : (fail++, console.log("FAIL", m)));
t((await req("/privacy")).status === 200, "privacy");
t((await req("/api/state")).status === 403, "auth");
t((await (await req("/api/img?key=s&id=x1&n=01", { method: "PUT", body: new Uint8Array([1, 2, 3]) })).json()).ok, "img");
t((await req("/m/x1/01.jpg")).status === 200, "serve img");
const past = new Date(Date.now() - 60000).toISOString(), fut = new Date(Date.now() + 3600e3).toISOString();
t((await (await req("/api/queue?key=s", { method: "POST", body: JSON.stringify({ id: "x1", slot: past, n: 6, caption: "cap" }) })).json()).ok, "queue past");
t((await (await req("/api/queue?key=s", { method: "POST", body: JSON.stringify({ id: "x2", slot: fut, n: 6 }) })).json()).ok, "queue future");
await w.scheduled({}, env, { waitUntil: (p) => p }); await new Promise((r) => setTimeout(r, 10));
const st = await (await req("/api/state?key=s")).json();
t(st.items[0].status === "draft_sent" && st.items[1].status === "queued", "tick " + JSON.stringify(st.items.map((i) => i.status)));
const init = calls.find((c) => c[0].includes("content/init"));
const body = JSON.parse(init[1]);
t(body.post_mode === "MEDIA_UPLOAD" && body.source_info.photo_images.length === 6 && body.source_info.photo_images[0] === "https://ap.example.workers.dev/m/x1/01.jpg", "tiktok body");
t(calls.some((c) => c[0].includes("sendMediaGroup")), "tg album");
t((await (await req("/api/queue?key=s", { method: "POST", body: JSON.stringify({ id: "x3", slot: past, n: 6 }) })).json()).error, "slot reuse blocked");
await req("/api/file?key=s&path=/m/tiktokABC.txt", { method: "PUT", body: "tiktok-developers-site-verification=XYZ" });
t((await (await req("/m/tiktokABC.txt")).text()).includes("XYZ"), "verify file");
// /setup без секретов: ключи из формы в KV, затем редирект в TikTok
const env2 = { DB, PUBLIC_ORIGIN: env.PUBLIC_ORIGIN }; store.delete("ap:cfg");
const req2 = (path, init) => w.fetch(new Request("https://ap.example.workers.dev" + path, init), env2);
t((await req2("/setup")).status === 200, "setup form");
const fd = new FormData(); fd.set("key", "awkey12345"); fd.set("secret", "sec_ABCDEFGH");
const rs = await req2("/setup", { method: "POST", body: fd });
t(rs.status === 302 && rs.headers.get("location").includes("client_key=awkey12345"), "setup saves + oauth");
const fd2 = new FormData(); fd2.set("key", "evil12345"); fd2.set("secret", "evil12345");
t((await req2("/setup", { method: "POST", body: fd2 })).status === 403, "setup locked after save");
t((await req2("/connect")).status === 403, "connect locked when token exists");
t((await req2("/api/state?key=s")).status === 403, "no AP_SECRET -> s rejected");
// бот через /setup-bot и режим telegram
const fb = new FormData(); fb.set("token", "123456:AAAAAAAAAAAAAAAAAAAAAAAAAAAA");
t((await req2("/setup-bot", { method: "POST", body: fb })).status === 200, "bot saved");
t((await (await req2("/setup-bot/check")).text()).includes("Готово"), "bot chat bound");
t(JSON.parse(store.get("ap:bot")).chat === 777, "chat stored");
store.delete("ap:mode"); calls.length = 0;
const now2 = new Date(Date.now() - 1000).toISOString();
const envS = { ...env2, AP_SECRET: "s" };
await w.fetch(new Request("https://ap.example.workers.dev/api/queue?key=s", { method: "POST", body: JSON.stringify({ id: "y1", slot: now2, n: 6, caption: "cap2", slot_local: "2026-12-21 09:00" }) }), envS);
await w.fetch(new Request("https://ap.example.workers.dev/api/run-now?key=s", { method: "POST" }), envS);
const st2 = await (await w.fetch(new Request("https://ap.example.workers.dev/api/state?key=s"), envS)).json();
const y1 = st2.items.find((i) => i.id === "y1");
t(y1 && y1.status === "sent_tg", "telegram mode " + JSON.stringify(y1));
t(!calls.some((c) => c[0].includes("content/init")) && calls.some((c) => c[0].includes("bot123456:") && c[0].includes("sendMediaGroup")), "tg only, new bot");
// PNG-файлы документами и перепривязка бота
await w.fetch(new Request("https://ap.example.workers.dev/api/img?key=s&id=z1&n=01&ext=png", { method: "PUT", body: new Uint8Array([9]) }), envS);
t((await w.fetch(new Request("https://ap.example.workers.dev/m/z1/01.png"), envS)).status === 200, "serve png");
for (const n of ["01","02","03","04","05","06"]) await w.fetch(new Request(`https://ap.example.workers.dev/api/img?key=s&id=z1&n=${n}&ext=png`, { method: "PUT", body: new Uint8Array([1]) }), envS);
calls.length = 0;
await w.fetch(new Request("https://ap.example.workers.dev/api/queue?key=s", { method: "POST", body: JSON.stringify({ id: "z1", slot: new Date(Date.now() - 2000).toISOString(), n: 6, png: true, caption: "c" }) }), envS);
await w.fetch(new Request("https://ap.example.workers.dev/api/run-now?key=s", { method: "POST" }), envS);
const mg = calls.find((c) => c[0].includes("sendMediaGroup"));
t(mg && mg[1] instanceof FormData && JSON.parse(mg[1].get("media"))[0].type === "document", "png as documents");
// отчёт текстом в бот: длинный режется, без звука, только с ключом
calls.length = 0;
const nt = await (await w.fetch(new Request("https://ap.example.workers.dev/api/notify?key=s", { method: "POST", body: JSON.stringify({ silent: true, text: ("строка отчёта\n").repeat(700) }) }), envS)).json();
const sm = calls.filter((c) => c[0].includes("sendMessage")).map((c) => JSON.parse(c[1]));
t(nt.ok && nt.parts === 3 && sm.length === 3 && sm.every((m) => m.text.length <= 4000 && m.chat_id === 777 && m.disable_notification === true), "notify split " + JSON.stringify(nt));
t((await w.fetch(new Request("https://ap.example.workers.dev/api/notify", { method: "POST", body: "{\"text\":\"x\"}" }), envS)).status === 403, "notify needs key");
const rb = await (await w.fetch(new Request("https://ap.example.workers.dev/api/bot-rebind?key=s", { method: "POST" }), envS)).json();
t(rb.ok && rb.start.includes("ap_test_bot?start=") && !JSON.parse(store.get("ap:bot")).chat, "rebind");
// звуки Босса из бота: короткая ссылка, повтор, чужой чат, чужой сайт
{
  const old = globalThis.fetch, bot = JSON.parse(store.get("ap:bot") || "{}"), E = { DB, AP_SECRET: "s", BOT_TOKEN: "b" }, adm = store.get("admin:chat"); let sent = [], hosts = [], offs = [];
  store.set("admin:chat", "777");
  const msg = (i, text, chat = 777) => ({ update_id: i, message: { chat: { id: chat }, text } });
  globalThis.fetch = async (u, o = {}) => { u = String(u);
    if (u.includes("/getUpdates")) { offs.push(JSON.parse(o.body).offset); return new Response(JSON.stringify({ ok: true, result: offs.length > 1 ? [] : [msg(5, "♬ Песня https://vm.tiktok.com/ZAB1/"), msg(6, "https://www.tiktok.com/music/original-sound-7706684437890829058"), msg(7, "https://www.tiktok.com/music/x-7000000000000000001", 13), msg(8, "https://evil.com/music/x-7000000000000000002 и https://vm.tiktok.com/BAD/")] })); }
    if (u.includes("/sendMessage")) { sent.push(JSON.parse(o.body).text); return new Response('{"ok":true}'); }
    hosts.push(u); return new Response(null, { status: 302, headers: { location: u.includes("ZAB1") ? "https://www.tiktok.com/music/pesnya-7706684437890829058?x=1" : "https://evil.com/music/a-7000000000000000003" } }); };
  const go = async () => (await w.fetch(new Request("https://ap.example.workers.dev/api/sounds?key=s", { method: "POST" }), E)).json();
  const r1 = await go(), r2 = await go();
  t(r1.added === 1 && r1.bad === 1 && r1.sounds.length === 1 && r1.sounds[0].id === "7706684437890829058" && r1.sounds[0].title === "♬ Песня" && sent.length === 1 && !hosts.some((h) => h.includes("evil")), "sounds from bot " + JSON.stringify(r1));
  t(r2.added === 0 && r2.sounds.length === 1 && offs[1] === 9, "sounds not re-read");
  t((await w.fetch(new Request("https://ap.example.workers.dev/api/sounds", { method: "POST" }), E)).status === 403, "sounds need key");
  if (adm === undefined) store.delete("admin:chat"); else store.set("admin:chat", adm); globalThis.fetch = old;
}
// автопубликация через Zernio
{
  const E = { DB, AP_SECRET: "s", BOT_TOKEN: "b" }, q = (path, init) => w.fetch(new Request("https://ap.example.workers.dev" + path, init), E);
  const old = globalThis.fetch; let fail = false, zc = [];
  globalThis.fetch = async (u, o = {}) => { u = String(u); if (!u.startsWith("https://zernio.com/")) return old(u, o); zc.push([u, o]);
    const R = (b, s) => new Response(JSON.stringify(b), { status: s || 200 });
    if (u.endsWith("/accounts")) return R({ accounts: o.headers.Authorization.includes("good") ? [{ _id: "acc1", platform: "tiktok", username: "@molodoy.uspeh" }] : [{ _id: "x", platform: "tiktok", username: "evil" }] });
    if (fail) return R({ post: { _id: "zf", status: "failed", platforms: [{ status: "failed", errorMessage: "nope" }] } }, 207);
    return R({ post: { _id: "z1", status: "published", platforms: [{ status: "published", platformPostUrl: "https://tt/1" }] } }, 201); };
  const form = (k) => { const f = new FormData(); f.set("key", k); return { method: "POST", body: f }; };
  t((await q("/setup-post")).status === 200, "post form");
  t((await q("/setup-post", form("evil_key_1234567890"))).status === 400 && !store.has("ap:zer"), "foreign key refused");
  t((await q("/setup-post", form("good_key_1234567890"))).status === 200 && JSON.parse(store.get("ap:zer")).account === "acc1", "key saved");
  t((await (await q("/api/mode?key=s&mode=auto", { method: "POST" })).json()).ok, "mode auto");
  const add = (id, ago) => q("/api/queue?key=s", { method: "POST", body: JSON.stringify({ id, slot: new Date(Date.now() - ago).toISOString(), n: 7, title: "T", caption: "cap #x" }) });
  const item = async (id) => (await (await q("/api/state?key=s")).json()).items.find((i) => i.id === id);
  await add("a1", 5000); zc = []; calls.length = 0; await q("/api/run-now?key=s", { method: "POST" });
  const zp = () => zc.filter((c) => c[0].endsWith("/posts")), b = JSON.parse(zp()[0][1].body), a1 = await item("a1");
  t(zp().length === 1 && zp()[0][1].headers["Idempotency-Key"] === "ap-a1" && b.mediaItems.length === 7 && b.tiktokSettings.auto_add_music === true && !b.tiktokSettings.musicSoundInfo && b.tiktokSettings.description === "cap #x", "zernio body");
  t(a1.tt.url === "https://tt/1" && a1.status === "published" && !calls.length, "auto published, nothing to tg " + JSON.stringify(a1));
  zc = []; await q("/api/post-now?key=s&id=a1", { method: "POST" });
  t(zc.length === 1 && zc[0][0].endsWith("/posts/z1") && !zc[0][1].body, "post-now does not post twice");
  fail = true; await add("a2", 4000); calls.length = 0; await q("/api/run-now?key=s", { method: "POST" });
  const a2 = await item("a2");
  t(a2.status === "sent_tg" && a2.tt.error === "nope" && calls.some((c) => String(c[1]).includes("выложи вручную")), "fallback to manual " + JSON.stringify(a2));
  zc = []; await q("/api/post-now?key=s&id=a2", { method: "POST" });
  t(zc.length === 1 && zc[0][0].endsWith("/posts/zf/retry"), "failed post is retried, not duplicated");
  zc = []; calls.length = 0; const tgr = await (await q("/api/post-now?key=s&id=a2&tg=1", { method: "POST" })).json();
  t(tgr.status === "sent_tg" && zc.length === 1 && calls.some((c) => c[0].includes("sendMediaGroup")), "late failure -> tg " + JSON.stringify(tgr));
  // звук Босса: принят → стоит в посте; отклонён → ровно один новый пост с музыкой от TikTok; закрытый тест
  const addM = (id, ago, x) => q("/api/queue?key=s", { method: "POST", body: JSON.stringify({ id, slot: new Date(Date.now() - ago).toISOString(), n: 6, title: "T", caption: "c", music: { id: "777" }, ...x }) });
  fail = false; await addM("m1", 3000, { private: true }); zc = []; await q("/api/run-now?key=s", { method: "POST" });
  const mb = JSON.parse(zp()[0][1].body).tiktokSettings;
  t(zp().length === 1 && mb.musicSoundInfo.musicSoundId === "777" && !mb.auto_add_music && mb.privacy_level === "SELF_ONLY", "own sound, private");
  const zf = globalThis.fetch;
  globalThis.fetch = async (u, o = {}) => String(u).endsWith("/posts") && String(o.body).includes("musicSoundInfo") ? (zc.push([String(u), o]), new Response(JSON.stringify({ error: "bad sound" }), { status: 400 })) : zf(u, o);
  await addM("m2", 2000); zc = []; calls.length = 0; await q("/api/run-now?key=s", { method: "POST" });
  const m2 = await item("m2");
  t(zp().length === 2 && zp()[1][1].headers["Idempotency-Key"] === "ap-m2-2" && JSON.parse(zp()[1][1].body).tiktokSettings.auto_add_music && m2.status === "published" && m2.music_refused.id === "777" && !calls.length, "refused sound -> auto music " + JSON.stringify(m2));
  globalThis.fetch = async (u, o = {}) => { if (String(u).endsWith("/posts")) { zc.push([String(u), o]); throw new Error("timeout"); } return zf(u, o); };
  await addM("m3", 1000); zc = []; await q("/api/run-now?key=s", { method: "POST" });
  t(zp().length === 1 && (await item("m3")).music.id === "777", "network error does not create a second post");
  globalThis.fetch = zf;
  t(!JSON.stringify(await (await q("/api/state?key=s")).json()).includes("good_key"), "key never exposed");
  t((await q("/api/post-now?id=a1", { method: "POST" })).status === 403, "post-now needs auth");
  globalThis.fetch = old;
}
// будильник: слот выходит без задачи Claude, один раз, поздний сбой уходит в бот
{
  const old = globalThis.fetch, m = new Map(); let alarmAt = null, posts = [], state = "processing", bot = 0;
  for (const k of [...store.keys()]) if (k.startsWith("ap:q:")) store.delete(k);
  globalThis.fetch = async (u, o = {}) => { u = String(u); await new Promise((r) => setTimeout(r, 5));
    if (!u.startsWith("https://zernio.com/")) { bot++; return new Response('{"ok":true}'); }
    if (u.endsWith("/posts")) posts.push(JSON.parse(o.body).tiktokSettings.description);
    return new Response(JSON.stringify({ post: { _id: "p" + posts.length, platforms: [{ status: state, platformPostUrl: "https://tt/p" }] } }), { status: 200 }); };
  const storage = { async put(k, v) { m.set(k, v); }, async delete(k) { m.delete(k); }, async list() { return new Map(m); }, async setAlarm(t) { alarmAt = t; } };
  const E = { DB, AP_SECRET: "s", BOT_TOKEN: "b" }; const T = new Ticker({ storage }, E);
  E.TICK = { idFromName: (n) => n, get: () => ({ fetch: (r) => T.fetch(r instanceof Request ? r : new Request(r)) }) };
  const q = (path, body) => w.fetch(new Request("https://ap.example.workers.dev" + path, { method: "POST", body }), E);
  const real = Date.now; let shift = 0; Date.now = () => real() + shift;
  const get = async (id) => (await (await w.fetch(new Request("https://ap.example.workers.dev/api/state?key=s"), E)).json()).items.find((i) => i.id === id);
  const add = async (id, inMs) => (await q("/api/queue?key=s", JSON.stringify({ id, slot: new Date(Date.now() + inMs).toISOString(), n: 6, caption: id, title: "t" }))).json();
  const r = await add("d1", 3600e3); await add("d2", 2 * 3600e3);
  t(r.alarm === true && Math.abs(alarmAt - Date.now() - 3600e3) < 2000, "alarm set to nearest slot");
  await T.alarm(); t(posts.length === 0, "nothing before slot");
  shift = 3600e3 + 500; await Promise.all([T.alarm(), q("/api/run-now?key=s"), q("/api/run-now?key=s")]);
  t(posts.length === 1 && posts[0] === "d1" && (await get("d1")).status === "published" && (await get("d2")).status === "queued", "alarm + run-now = one post " + posts);
  t(alarmAt > Date.now(), "next alarm planned");
  state = "published"; shift += 4 * 60e3; await T.alarm();
  t((await get("d1")).tt.status === "published" && posts.length === 1, "status settled, no second post");
  state = "processing"; shift = 2 * 3600e3 + 500; await T.alarm(); state = "failed"; bot = 0; shift += 4 * 60e3; await T.alarm();
  t((await get("d2")).status === "sent_tg" && posts.length === 2 && bot > 0, "late failure -> bot " + JSON.stringify(await get("d2")));
  const n = bot; shift += 9 * 60e3; await T.alarm(); t(bot === n && posts.length === 2, "failure reported once");
  t((await q("/api/run-now")).status === 403, "run-now via ticker needs key");
  Date.now = real; globalThis.fetch = old;
}
console.log(`${ok} ok, ${fail} fail`); process.exit(fail ? 1 : 0);
