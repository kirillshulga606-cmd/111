// Локальная проверка воркера с поддельными KV, TikTok и Telegram: node test.mjs
import w from "./worker.js";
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
console.log(`${ok} ok, ${fail} fail`); process.exit(fail ? 1 : 0);
