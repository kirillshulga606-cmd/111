// Автопилот MY (@my.all.about.ai): отдельный Cloudflare Worker. Первый канал не трогает:
// свои ключи в KV с префиксом "my:"; из ключей первого канала только ЧИТАЕТ ap:bot (чат Босса для сообщений о сбое).
// Привязка: DB = KV course_bot_db. Расписание дёргают задачи Claude через POST /api/run-now.
const TT_USER = "my.all.about.ai", ZER = "https://zernio.com/api/v1", DAY = 86400;
const AP_KEY_SHA = "aefed2264404756549953af3078dca0f36abf05836a0e77760cc7a15696e6a84"; // сам ключ: /mnt/project-files/my/autopilot/api-key.txt
const json = (o, status = 200) => new Response(JSON.stringify(o, null, 1), { status, headers: { "content-type": "application/json; charset=utf-8" } });
const html = (b, status = 200) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:system-ui;max-width:640px;margin:40px auto;padding:0 20px;line-height:1.5">${b}`, { status, headers: { "content-type": "text/html; charset=utf-8" } });
async function sha(s) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join(""); }
async function zer(key, path, body, idem) {
  const r = await fetch(ZER + path, { method: body ? "POST" : "GET", headers: { Authorization: `Bearer ${key}`, "content-type": "application/json", ...(idem ? { "Idempotency-Key": idem } : {}) }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({})); j.http = r.status; return j;
}
function zerResult(j, old = {}) {
  const post = j.post || j, pl = (post.platforms || [])[0] || {};
  return { id: post._id || j.existingPostId || old.id, status: pl.status || post.status || (j.http >= 400 ? "failed" : "unknown"), url: pl.platformPostUrl || old.url, error: pl.errorMessage || (j.http >= 400 ? `${j.http}: ${j.error || j.message || ""}` : undefined) };
}
const live = (tt) => !!(tt && tt.id && tt.status !== "failed");
// ключ Zernio уже сохранён первым автопилотом (ap:zer): только читаем и находим в нём аккаунт MY
async function zerCfg(env) {
  const k = JSON.parse((await env.DB.get("ap:zer")) || "null"); if (!k) return null;
  const j = await zer(k.key, "/accounts");
  const a = (j.accounts || []).find((x) => x.platform === "tiktok" && String(x.username || "").replace(/^@/, "").toLowerCase() === TT_USER);
  return a ? { key: k.key, account: a._id } : null;
}
async function zerPost(env, origin, item) {
  const c = await zerCfg(env); if (!c) return { status: "failed", error: "TikTok MY не найден в Zernio" };
  if (item.music && item.tt && item.tt.status === "failed") { item.music_refused = item.music; item.music = null; item.tt = null; } // звук не приняли: тот же пост с музыкой TikTok
  if (item.tt && item.tt.id) return zerResult(await zer(c.key, `/posts/${item.tt.id}${item.tt.status === "failed" ? "/retry" : ""}`, item.tt.status === "failed" ? {} : undefined), item.tt);
  const body = { content: (item.title || "").slice(0, 89), publishNow: true, platforms: [{ platform: "tiktok", accountId: c.account }],
    mediaItems: Array.from({ length: item.n }, (_, i) => ({ type: "image", url: `${origin}/m/${item.id}/${String(i + 1).padStart(2, "0")}.jpg` })),
    tiktokSettings: { draft: !!item.draft, ...(item.draft ? {} : item.music ? { musicSoundInfo: { musicSoundId: item.music.id } } : { auto_add_music: true }), privacy_level: "PUBLIC_TO_EVERYONE", allow_comment: true, media_type: "photo", photo_cover_index: 0, description: (item.caption || "").slice(0, 3900), content_preview_confirmed: true, express_consent_given: true } };
  const out = zerResult(await zer(c.key, "/posts", body, `my-${item.id}${item.music_refused ? "-2" : ""}`));
  if (item.music && !item.draft && out.status === "failed" && (out.id || /^4\d\d/.test(out.error || ""))) { item.tt = out; return zerPost(env, origin, item); }
  return out;
}
async function notify(env, text, silent) {
  const b = JSON.parse((await env.DB.get("ap:bot")) || "null"); const token = env.BOT_TOKEN || (b && b.token);
  const chat = (b && b.chat) || (await env.DB.get("admin:chat")); if (!token || !chat) return { ok: false, description: "no bot" };
  const r = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: chat, text: text.slice(0, 4000), disable_notification: !!silent }) });
  return r.json();
}
async function publish(env, origin, key, item) {
  item.tt = await zerPost(env, origin, item).catch((e) => ({ status: "failed", error: String(e) }));
  item.status = live(item.tt) ? "published" : "failed";
  await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY });
  if (item.status === "failed") await notify(env, `⚠️ MY: карусель «${item.title || item.id}» не опубликовалась: ${item.tt.error || "ошибка"}`);
}
async function queue(env) {
  const names = []; let cursor;
  do { const l = await env.DB.list({ prefix: "my:q:", cursor }); names.push(...l.keys.map((k) => k.name)); cursor = l.list_complete ? null : l.cursor; } while (cursor);
  const out = []; for (const k of names.sort()) { const v = JSON.parse((await env.DB.get(k)) || "null"); if (v) out.push([k, v]); }
  return out;
}
export default {
  async fetch(req, env) {
    const url = new URL(req.url), p = url.pathname;
    const m = p.match(/^\/m\/([\w-]+)\/(\d\d)\.jpg$/);
    if (m) { const b = await env.DB.get(`my:img:${m[1]}:${m[2]}`, "arrayBuffer"); return b ? new Response(b, { headers: { "content-type": "image/jpeg" } }) : new Response("not found", { status: 404 }); }
    if (!p.startsWith("/api/")) return html("<h1>MY Studio</h1>");
    const k = req.headers.get("x-ap-key") || "";
    if (!k || (await sha(k)) !== AP_KEY_SHA) return json({ error: "forbidden" }, 403);
    if (p === "/api/img" && req.method === "PUT") {
      const id = url.searchParams.get("id"), n = url.searchParams.get("n");
      if (!/^[\w-]+$/.test(id || "") || !/^\d\d$/.test(n || "")) return json({ error: "bad id/n" }, 400);
      await env.DB.put(`my:img:${id}:${n}`, await req.arrayBuffer(), { expirationTtl: 5 * DAY }); return json({ ok: true });
    }
    if (p === "/api/queue" && req.method === "POST") {
      const it = await req.json(); if (!it.id || !it.slot || !it.n) return json({ error: "need id, slot, n" }, 400);
      const key = `my:q:${new Date(it.slot).toISOString()}`, old = JSON.parse((await env.DB.get(key)) || "null");
      if (old && old.status !== "queued") return json({ error: "slot already used", old }, 409);
      await env.DB.put(key, JSON.stringify({ ...it, slot: new Date(it.slot).toISOString(), status: "queued" }), { expirationTtl: 60 * DAY }); return json({ ok: true });
    }
    if (p === "/api/state") return json({ now: new Date().toISOString(), autopost: !!(await zerCfg(env)), items: (await queue(env)).map((x) => x[1]) });
    if (p === "/api/run-now" && req.method === "POST") {
      for (const [key, it] of await queue(env)) {
        if (it.status !== "queued" || Date.parse(it.slot) > Date.now()) continue;
        if (Date.now() - Date.parse(it.slot) > 3 * 3600e3) { it.status = "skipped_late"; await env.DB.put(key, JSON.stringify(it), { expirationTtl: 60 * DAY }); continue; }
        await publish(env, url.origin, key, it);
      }
      return json({ ok: true });
    }
    if (p === "/api/post-now" && req.method === "POST") {
      const hit = (await queue(env)).find(([, v]) => v.id === url.searchParams.get("id")); if (!hit) return json({ error: "no item" }, 404);
      const [key, it] = hit; if (!it.tt) return json({ error: "not sent yet", status: it.status }, 409);
      it.tt = await zerPost(env, url.origin, it); if (live(it.tt)) it.status = "published"; await env.DB.put(key, JSON.stringify(it), { expirationTtl: 60 * DAY });
      return json({ ok: live(it.tt), tt: it.tt });
    }
    if (p === "/api/stats") {
      const c = await zerCfg(env); if (!c) return json({ error: "no account" }, 502);
      const j = await zer(c.key, `/analytics?accountId=${c.account}&limit=100&page=${Number(url.searchParams.get("page")) || 1}`);
      return json(j, j.http);
    }
    if (p === "/api/notify" && req.method === "POST") { const b = await req.json(); return json(await notify(env, String(b.text || ""), b.silent)); }
    return json({ error: "unknown" }, 404);
  },
};
