// Автопилот «Молодой успех»: Cloudflare Worker (бесплатный план).
// 1) хранит готовые карусели (JPG) и отдаёт их TikTok по проверенному URL-префиксу /m/
// 2) по расписанию кладёт карусель в черновики TikTok (Content Posting API, MEDIA_UPLOAD)
// 3) шлёт превью и подпись Боссу в Telegram (тот же бот, что продаёт курс)
// 4) отдаёт статистику роликов (Display API) утренней задаче Claude
//
// Привязки: DB = KV course_bot_db (общий с ботом, ключи автопилота с префиксом ap:)
// Секреты: BOT_TOKEN, TT_CLIENT_KEY, TT_CLIENT_SECRET, AP_SECRET
// Cron: */10 * * * *

// файлы подтверждения URL-префикса TikTok (публичные, не секрет)
const VERIFY = { "/tiktok7Q2tUom1ktM8K2AbZrrw4KNuOJUdboxu.txt": "tiktok-developers-site-verification=7Q2tUom1ktM8K2AbZrrw4KNuOJUdboxu" };
const TT = "https://open.tiktokapis.com";
const SCOPES = "user.info.basic,video.upload,video.list";
const DAY = 86400;

const html = (body, status = 200) =>
  new Response(`<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Молодой успех Studio</title>
<style>body{font-family:system-ui,sans-serif;max-width:720px;margin:40px auto;padding:0 20px;line-height:1.55;color:#111}a{color:#016030}nav a{margin-right:18px}</style></head>
<body><nav><a href="/">Главная</a><a href="/privacy">Privacy Policy</a><a href="/terms">Terms of Service</a></nav>${body}</body></html>`,
    { status, headers: { "content-type": "text/html; charset=utf-8" } });
const json = (o, status = 200) => new Response(JSON.stringify(o, null, 1), { status, headers: { "content-type": "application/json; charset=utf-8" } });

const HOME = `<h1>Молодой успех Studio</h1>
<p>Molodoy Uspeh Studio is a content studio that publishes educational photo carousels about young entrepreneurs, startups and personal finance on the TikTok account @molodoy.uspeh.</p>
<p>Our studio tool prepares carousels and sends them to the creator's TikTok inbox as drafts. The creator reviews every draft, adds music and publishes it in the TikTok app. We also read basic statistics of our own videos to plan future content.</p>
<p>Contact: via Telegram @Buenos_Dias007.</p>`;
const PRIVACY = `<h1>Privacy Policy</h1><p>Last updated: December 20, 2026.</p>
<p>Molodoy Uspeh Studio is used only by the owner of the TikTok account @molodoy.uspeh. When the owner logs in with TikTok, we receive an access token, the account's open ID and basic profile info, and the list of the account's own videos with their view, like, comment and share counts.</p>
<p>We use this data only to upload drafts to the owner's TikTok inbox and to measure which of our own posts perform better. We do not sell or share data with third parties. Tokens are stored encrypted at rest on Cloudflare and can be revoked at any time in TikTok settings (Security → Manage app permissions). To delete all stored data, contact us via Telegram @Buenos_Dias007.</p>`;
const TERMS = `<h1>Terms of Service</h1><p>Last updated: December 20, 2026.</p>
<p>Molodoy Uspeh Studio is a private content tool of the @molodoy.uspeh studio. By logging in with TikTok you allow the tool to upload content drafts to your TikTok inbox and to read statistics of your own videos. You stay responsible for every post you publish and for following the TikTok Community Guidelines. The service is provided as is, without warranties. You can stop using it at any time by revoking access in TikTok settings.</p>`;

// ключ: заголовок X-AP-Key (его подставляет облачное окружение Claude как секрет сети) или ?key= (ссылка /auth для Босса)
const authed = (url, env, req) => !!env.AP_SECRET && (url.searchParams.get("key") === env.AP_SECRET || (req && req.headers.get("x-ap-key") === env.AP_SECRET));

async function tgCall(env, method, body) {
  if (!env.BOT_TOKEN) return { ok: false, description: "no BOT_TOKEN" };
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  return r.json();
}
async function tgAdmin(env, text, extra = {}) {
  const chat = await env.DB.get("admin:chat");
  if (!chat) return;
  return tgCall(env, "sendMessage", { chat_id: chat, text, disable_web_page_preview: true, ...extra });
}

// ── TikTok OAuth ─────────────────────────────────────────────
async function ttToken(env) {
  const t = JSON.parse((await env.DB.get("ap:tt:token")) || "null");
  if (!t) return null;
  if (Date.now() / 1000 < t.expires_at - 300) return t.access_token;
  const r = await fetch(`${TT}/v2/oauth/token/`, {
    method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_key: env.TT_CLIENT_KEY, client_secret: env.TT_CLIENT_SECRET, grant_type: "refresh_token", refresh_token: t.refresh_token }) });
  const j = await r.json();
  if (!j.access_token) { await tgAdmin(env, "⚠️ Автопилот: TikTok разлогинился, нужно заново войти по ссылке /auth"); return null; }
  await saveToken(env, j);
  return j.access_token;
}
async function saveToken(env, j) {
  const now = Math.floor(Date.now() / 1000);
  await env.DB.put("ap:tt:token", JSON.stringify({ access_token: j.access_token, refresh_token: j.refresh_token, open_id: j.open_id, scope: j.scope,
    expires_at: now + (j.expires_in || DAY), refresh_expires_at: now + (j.refresh_expires_in || 365 * DAY) }));
}
async function ttPost(env, path, body) {
  const tok = await ttToken(env);
  if (!tok) return { error: { code: "no_token" } };
  const r = await fetch(TT + path, { method: "POST", headers: { Authorization: `Bearer ${tok}`, "content-type": "application/json; charset=UTF-8" }, body: JSON.stringify(body) });
  return r.json();
}

// ── Очередь ──────────────────────────────────────────────────
// ap:q:<slotISO_UTC>  → {id, slot, title, caption, n, rubric, topic, status}
async function listQueue(env, prefix = "ap:q:") {
  const out = []; let cursor;
  do { const l = await env.DB.list({ prefix, cursor }); for (const k of l.keys) out.push(k.name); cursor = l.list_complete ? null : l.cursor; } while (cursor);
  return out.sort();
}

async function publish(env, origin, key, item) {
  const urls = Array.from({ length: item.n }, (_, i) => `${origin}/m/${item.id}/${String(i + 1).padStart(2, "0")}.jpg`);
  const caption = (item.caption || "").slice(0, 3900);
  const j = await ttPost(env, "/v2/post/publish/content/init/", {
    post_info: { title: (item.title || "").slice(0, 89), description: caption },
    source_info: { source: "PULL_FROM_URL", photo_cover_index: 0, photo_images: urls },
    post_mode: "MEDIA_UPLOAD", media_type: "PHOTO" });
  const code = j.error && j.error.code;
  item.status = code === "ok" ? "draft_sent" : "failed";
  item.publish_id = j.data && j.data.publish_id;
  item.error = code === "ok" ? undefined : `${code}: ${j.error && j.error.message}`;
  item.sent_at = new Date().toISOString();
  await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY });

  const chat = await env.DB.get("admin:chat");
  if (chat) {
    await tgCall(env, "sendMediaGroup", { chat_id: chat, media: urls.map((u) => ({ type: "photo", media: u })) });
    const head = code === "ok"
      ? "✅ Черновик в TikTok готов. Открой уведомление в TikTok → поставь звук → «Опубликовать»."
      : `⚠️ Не удалось отправить в TikTok (${item.error}). Слот пропущен, картинки выше, можно выложить вручную.`;
    await tgCall(env, "sendMessage", { chat_id: chat, text: `${head}\n\nПодпись (зажми, чтобы скопировать):\n\n${caption}` });
  }
}

async function tick(env, origin) {
  const now = Date.now();
  for (const key of await listQueue(env)) {
    const item = JSON.parse((await env.DB.get(key)) || "null");
    if (!item || item.status !== "queued") continue;
    const t = Date.parse(item.slot);
    if (t > now) continue;
    if (now - t > 3 * 3600 * 1000) { item.status = "skipped_late"; await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY }); continue; }
    await publish(env, origin, key, item);
  }
}

async function stats(env) {
  const tok = await ttToken(env);
  if (!tok) return { error: "no_token" };
  const fields = "id,title,video_description,create_time,cover_image_url,share_url,view_count,like_count,comment_count,share_count,duration";
  const videos = []; let cursor; let more = true;
  for (let i = 0; i < 5 && more; i++) {
    const r = await fetch(`${TT}/v2/video/list/?fields=${fields}`, { method: "POST", headers: { Authorization: `Bearer ${tok}`, "content-type": "application/json" }, body: JSON.stringify({ max_count: 20, ...(cursor ? { cursor } : {}) }) });
    const j = await r.json();
    if (!j.data) return { error: j.error, videos };
    videos.push(...(j.data.videos || [])); cursor = j.data.cursor; more = j.data.has_more;
  }
  return { videos };
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url); const p = url.pathname;
    if (VERIFY[p]) return new Response(VERIFY[p]);
    if (p === "/") return html(HOME);
    if (p === "/privacy") return html(PRIVACY);
    if (p === "/terms") return html(TERMS);

    // картинки для TikTok и Telegram
    let m = p.match(/^\/m\/([\w-]+)\/(\d\d)\.jpg$/);
    if (m) {
      const b = await env.DB.get(`ap:img:${m[1]}:${m[2]}`, "arrayBuffer");
      return b ? new Response(b, { headers: { "content-type": "image/jpeg", "cache-control": "public, max-age=86400" } }) : new Response("not found", { status: 404 });
    }
    // файлы подтверждения домена/префикса TikTok (кладёт Claude или Босс через /api/file)
    const f = await env.DB.get(`ap:file:${p}`);
    if (f !== null) return new Response(f, { headers: { "content-type": "text/plain; charset=utf-8" } });

    // OAuth: Босс открывает /auth?key=… один раз
    if (p === "/auth") {
      if (!authed(url, env)) return html("<p>нет доступа</p>", 403);
      const state = crypto.randomUUID(); await env.DB.put(`ap:oauth:${state}`, "1", { expirationTtl: 900 });
      const q = new URLSearchParams({ client_key: env.TT_CLIENT_KEY, scope: SCOPES, response_type: "code", redirect_uri: `${url.origin}/callback`, state });
      return Response.redirect(`https://www.tiktok.com/v2/auth/authorize/?${q}`, 302);
    }
    if (p === "/callback") {
      const state = url.searchParams.get("state");
      if (!state || !(await env.DB.get(`ap:oauth:${state}`))) return html("<p>Ссылка устарела, открой /auth ещё раз.</p>", 400);
      const r = await fetch(`${TT}/v2/oauth/token/`, { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ client_key: env.TT_CLIENT_KEY, client_secret: env.TT_CLIENT_SECRET, code: url.searchParams.get("code") || "", grant_type: "authorization_code", redirect_uri: `${url.origin}/callback` }) });
      const j = await r.json();
      if (!j.access_token) return html(`<p>TikTok не дал доступ: ${JSON.stringify(j)}</p>`, 400);
      await saveToken(env, j);
      return html(`<h1>Готово ✅</h1><p>TikTok подключён (права: ${j.scope}). Эту страницу можно закрыть.</p>`);
    }

    // API для утренней задачи Claude (ключ AP_SECRET)
    if (p.startsWith("/api/")) {
      if (!authed(url, env, req)) return json({ error: "forbidden" }, 403);
      if (p === "/api/img" && req.method === "PUT") {
        const id = url.searchParams.get("id"), n = url.searchParams.get("n");
        if (!/^[\w-]+$/.test(id || "") || !/^\d\d$/.test(n || "")) return json({ error: "bad id/n" }, 400);
        await env.DB.put(`ap:img:${id}:${n}`, await req.arrayBuffer(), { expirationTtl: 5 * DAY });
        return json({ ok: true, url: `${url.origin}/m/${id}/${n}.jpg` });
      }
      if (p === "/api/queue" && req.method === "POST") {
        const it = await req.json();
        if (!it.id || !it.slot || !it.n) return json({ error: "need id, slot (UTC ISO), n" }, 400);
        const key = `ap:q:${new Date(it.slot).toISOString()}`;
        const old = JSON.parse((await env.DB.get(key)) || "null");
        if (old && old.status !== "queued") return json({ error: "slot already used", old }, 409);
        await env.DB.put(key, JSON.stringify({ ...it, slot: new Date(it.slot).toISOString(), status: "queued" }), { expirationTtl: 60 * DAY });
        return json({ ok: true, key });
      }
      if (p === "/api/cancel" && req.method === "POST") {
        const key = `ap:q:${new Date(url.searchParams.get("slot")).toISOString()}`;
        const it = JSON.parse((await env.DB.get(key)) || "null"); if (!it) return json({ error: "no slot" }, 404);
        it.status = "cancelled"; await env.DB.put(key, JSON.stringify(it), { expirationTtl: 60 * DAY }); return json({ ok: true });
      }
      if (p === "/api/file" && req.method === "PUT") {
        const path = url.searchParams.get("path"); if (!path || !path.startsWith("/")) return json({ error: "path" }, 400);
        await env.DB.put(`ap:file:${path}`, await req.text()); return json({ ok: true, url: url.origin + path });
      }
      if (p === "/api/state") {
        const items = []; for (const k of await listQueue(env)) items.push(JSON.parse(await env.DB.get(k)));
        const t = JSON.parse((await env.DB.get("ap:tt:token")) || "null");
        return json({ now: new Date().toISOString(), tiktok: t ? { open_id: t.open_id, scope: t.scope, refresh_expires_at: t.refresh_expires_at } : null,
          telegram_admin: !!(await env.DB.get("admin:chat")), items });
      }
      if (p === "/api/stats") return json(await stats(env));
      if (p === "/api/run-now" && req.method === "POST") { await tick(env, url.origin); return json({ ok: true }); }
      if (p === "/api/test-tg" && req.method === "POST") return json(await tgAdmin(env, "🤖 Автопилот на связи. Сюда будут приходить черновики каруселей."));
      return json({ error: "unknown" }, 404);
    }
    return new Response("not found", { status: 404 });
  },

  async scheduled(event, env, ctx) {
    const origin = env.PUBLIC_ORIGIN; // https://<имя>.<поддомен>.workers.dev
    ctx.waitUntil(tick(env, origin));
  },
};
