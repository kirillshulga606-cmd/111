// Автопилот «Молодой успех»: Cloudflare Worker (бесплатный план).
// 1) хранит готовые карусели (JPG) и отдаёт их TikTok по проверенному URL-префиксу /m/
// 2) по расписанию кладёт карусель в черновики TikTok (Content Posting API, MEDIA_UPLOAD)
// 3) шлёт превью и подпись Боссу в Telegram (тот же бот, что продаёт курс)
// 4) отдаёт статистику роликов (Display API) утренней задаче Claude
//
// Привязки: DB = KV course_bot_db (общий с ботом, ключи автопилота с префиксом ap:)
// Секреты (необязательно): BOT_TOKEN, TT_CLIENT_KEY, TT_CLIENT_SECRET, AP_SECRET.
// Без них: ключи TikTok Босс вставляет на странице /setup (хранятся в KV ap:cfg),
// ключ API для задач Claude проверяется по SHA-256 (AP_KEY_SHA), сам ключ лежит в autopilot/config.json приватного репо.
// Cron нет (лимит 5 на аккаунт). Слоты публикует будильник Ticker (Durable Object, привязка TICK): ставится при /api/queue.
// Без привязки TICK всё работает по-старому: слот дёргает задача Claude через POST /api/run-now.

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

// ключ API: заголовок X-AP-Key или ?key=; годится AP_SECRET (если задан) или ключ, чей SHA-256 = AP_KEY_SHA
const AP_KEY_SHA = "3290dd25f46d58114540ebc3068e19da64e82c390519229660ee31bbe1159122";
async function sha(s) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join(""); }
async function authed(url, env, req) {
  const k = url.searchParams.get("key") || (req && req.headers.get("x-ap-key")) || "";
  if (!k) return false;
  if (env.AP_SECRET && k === env.AP_SECRET) return true;
  return (await sha(k)) === AP_KEY_SHA;
}
// ключи приложения TikTok: секреты воркера или то, что Босс вставил на /setup
async function ttCfg(env) {
  if (env.TT_CLIENT_KEY && env.TT_CLIENT_SECRET) return { key: env.TT_CLIENT_KEY, secret: env.TT_CLIENT_SECRET };
  const c = JSON.parse((await env.DB.get("ap:cfg")) || "null");
  return c && c.key && c.secret ? c : null;
}
async function oauthRedirect(env, origin) {
  const c = await ttCfg(env); if (!c) return html("<p>Сначала вставьте ключи на странице <a href=\"/setup\">/setup</a>.</p>", 400);
  const state = crypto.randomUUID(); await env.DB.put(`ap:oauth:${state}`, "1", { expirationTtl: 900 });
  const q = new URLSearchParams({ client_key: c.key, scope: SCOPES, response_type: "code", redirect_uri: `${origin}/callback`, state });
  return Response.redirect(`https://www.tiktok.com/v2/auth/authorize/?${q}`, 302);
}
const SETUP = `<h1>Подключение автопилота</h1>
<p><b>1.</b> Откройте <a href="https://developers.tiktok.com/app/7721339261731178517/sandbox/7721339261731211285" target="_blank">страницу приложения TikTok</a>. В блоке <b>Credentials</b> нажмите стрелочку у <b>Client key</b> и скопируйте.</p>
<form method="post" style="display:grid;gap:14px;margin:20px 0">
<label><b>2.</b> Вставьте Client key<br><input name="key" required autocomplete="off" style="width:100%;font-size:18px;padding:10px"></label>
<label><b>3.</b> Так же скопируйте <b>Client secret</b> и вставьте сюда<br><input name="secret" required autocomplete="off" type="password" style="width:100%;font-size:18px;padding:10px"></label>
<button style="font-size:20px;padding:14px;background:#016030;color:#fff;border:0;border-radius:10px;cursor:pointer"><b>4.</b> Сохранить и войти в TikTok</button>
</form><p>После кнопки откроется TikTok: войдите в @molodoy.uspeh и нажмите «Разрешить».</p>`;

// Telegram: секрет BOT_TOKEN (+ admin:chat) или бот, которого Босс подключил на /setup-bot (KV ap:bot)
async function botCfg(env) {
  if (env.BOT_TOKEN) return { token: env.BOT_TOKEN, chat: await env.DB.get("admin:chat") };
  return JSON.parse((await env.DB.get("ap:bot")) || "null") || {};
}
async function tgRaw(token, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) });
  return r.json();
}
async function tgCall(env, method, body) {
  const b = await botCfg(env);
  if (!b.token) return { ok: false, description: "no bot" };
  return tgRaw(b.token, method, body);
}
async function tgAdmin(env, text, extra = {}) {
  const b = await botCfg(env);
  if (!b.token || !b.chat) return { ok: false, description: "no bot/chat" };
  return tgRaw(b.token, "sendMessage", { chat_id: b.chat, text, disable_web_page_preview: true, ...extra });
}
const BOT_FORM = `<h1>Telegram-бот автопилота</h1>
<p><b>1.</b> В Telegram откройте <a href="https://t.me/BotFather" target="_blank">@BotFather</a> и отправьте <b>/newbot</b>.</p>
<p><b>2.</b> Имя: <b>Молодой успех Автопилот</b>. Потом ник, который заканчивается на <b>bot</b>, например <b>molodoy_uspeh_post_bot</b> (если занят, добавьте цифру).</p>
<p><b>3.</b> BotFather пришлёт длинный ключ вида <code>123456789:AAH...</code>. Скопируйте его и вставьте сюда:</p>
<form method="post" style="display:grid;gap:14px;margin:20px 0">
<input name="token" required autocomplete="off" type="password" placeholder="123456789:AAH..." style="width:100%;font-size:18px;padding:10px">
<button style="font-size:20px;padding:14px;background:#016030;color:#fff;border:0;border-radius:10px;cursor:pointer"><b>4.</b> Сохранить</button></form>`;

const imgKey = (id, n, ext) => (ext === "png" ? `ap:img:${id}:${n}:png` : `ap:img:${id}:${n}`);
// альбом файлами (без сжатия Telegram): PNG из KV загружаем multipart, ссылкой Telegram документы-PNG не берёт
async function tgFiles(env, token, chat, item) {
  const fd = new FormData(); fd.set("chat_id", String(chat));
  const media = [];
  for (let i = 1; i <= item.n; i++) {
    const n = String(i).padStart(2, "0");
    const b = await env.DB.get(imgKey(item.id, n, "png"), "arrayBuffer");
    if (!b) return { ok: false, description: `no png ${n}` };
    fd.set(`f${n}`, new Blob([b], { type: "image/png" }), `${item.id}-${n}.png`);
    media.push({ type: "document", media: `attach://f${n}` });
  }
  fd.set("media", JSON.stringify(media));
  const r = await fetch(`https://api.telegram.org/bot${token}/sendMediaGroup`, { method: "POST", body: fd });
  return r.json();
}

// ── TikTok OAuth ─────────────────────────────────────────────
async function ttToken(env) {
  const t = JSON.parse((await env.DB.get("ap:tt:token")) || "null");
  if (!t) return null;
  if (Date.now() / 1000 < t.expires_at - 300) return t.access_token;
  const c = await ttCfg(env); if (!c) return null;
  const r = await fetch(`${TT}/v2/oauth/token/`, {
    method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_key: c.key, client_secret: c.secret, grant_type: "refresh_token", refresh_token: t.refresh_token }) });
  const j = await r.json();
  if (!j.access_token) { await tgAdmin(env, "⚠️ Автопилот: TikTok разлогинился, нужно заново войти (ссылку даст Claude)"); return null; }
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

// ── Автопубликация через Zernio (бесплатно, без ПК): ключ Босс вставляет на /setup-post, хранится в KV ap:zer ──
const ZER = "https://zernio.com/api/v1", TT_USER = "molodoy.uspeh";
async function zer(key, path, body, idem) {
  const r = await fetch(ZER + path, { method: body ? "POST" : "GET", headers: { Authorization: `Bearer ${key}`, "content-type": "application/json", ...(idem ? { "Idempotency-Key": idem } : {}) }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({})); j.http = r.status; return j;
}
async function zerAccount(key) {
  const j = await zer(key, "/accounts"); if (j.http !== 200) return { error: `ключ не принят (${j.http})` };
  const a = (j.accounts || []).find((x) => x.platform === "tiktok" && String(x.username || "").replace(/^@/, "").toLowerCase() === TT_USER);
  return a ? { account: a._id } : { error: `в Zernio не найден TikTok @${TT_USER}` };
}
function zerResult(j, old = {}) {
  const post = j.post || j, pl = (post.platforms || [])[0] || {};
  return { id: post._id || j.existingPostId || old.id, status: pl.status || post.status || (j.http >= 400 ? "failed" : "unknown"), url: pl.platformPostUrl || old.url,
    error: pl.errorMessage || (j.http >= 400 ? `${j.http}: ${j.error || j.message || ""}` : undefined) };
}
async function zerPost(env, origin, item) {
  const c = JSON.parse((await env.DB.get("ap:zer")) || "null"); if (!c) return { status: "failed", error: "Zernio не подключён" };
  if (zerRefused(item.tt) && item.music) { item.music_refused = item.music; item.music = null; item.tt = null; } // звук не приняли: тот же пост с музыкой от TikTok
  if (item.tt && item.tt.id) return zerResult(await zer(c.key, `/posts/${item.tt.id}${item.tt.status === "failed" ? "/retry" : ""}`, item.tt.status === "failed" ? {} : undefined), item.tt);
  const track = item.music || null; // {id} трека, если задан в очереди; иначе музыку подбирает сам TikTok (Босс 22.12: топ-100 не брать)
  const body = { content: (item.title || "").slice(0, 89), publishNow: true, platforms: [{ platform: "tiktok", accountId: c.account }],
    mediaItems: Array.from({ length: item.n }, (_, i) => ({ type: "image", url: `${origin}/m/${item.id}/${String(i + 1).padStart(2, "0")}.jpg` })),
    tiktokSettings: { privacy_level: item.private ? "SELF_ONLY" : "PUBLIC_TO_EVERYONE", allow_comment: true, media_type: "photo", photo_cover_index: 0, description: (item.caption || "").slice(0, 3900), ...(track ? { musicSoundInfo: { musicSoundId: track.id } } : { auto_add_music: true }), content_preview_confirmed: true, express_consent_given: true } };
  const out = zerResult(await zer(c.key, "/posts", body, `ap-${item.id}${item.music_refused ? "-2" : ""}`));
  if (track && zerLive(out)) { const u = JSON.parse((await env.DB.get("ap:music")) || "[]"); if (!u.includes(track.id)) await env.DB.put("ap:music", JSON.stringify([...u, track.id].slice(-500))); }
  if (track && zerRefused(out)) { item.tt = out; return zerPost(env, origin, item); }
  return out;
}
// точный отказ (пост создан и не прошёл, либо запрос отклонён 4xx); обрыв связи сюда не входит, чтобы не было двух постов
const zerRefused = (tt) => !!(tt && tt.status === "failed" && (tt.id || /^4\d\d/.test(tt.error || "")));
// Звуки Босса: ссылки «Поделиться → Telegram → бот». Берём сообщения из бота, номер звука достаём из ссылки (короткая раскрывается). KV ap:sounds
const soundId = (u) => (/\/music\/[^?#]*?(\d{15,})/.exec(u) || [])[1];
const ttHost = (u) => /^https:\/\/([a-z0-9-]+\.)*tiktok\.com\//i.test(u);
async function soundSync(env) {
  const list = JSON.parse((await env.DB.get("ap:sounds")) || "[]"), b = await botCfg(env); let added = 0, bad = 0;
  if (!b.token || !b.chat) return { ok: false, sounds: list };
  const off = +((await env.DB.get("ap:tgoff")) || 0), up = await tgRaw(b.token, "getUpdates", { offset: off, allowed_updates: ["message"] });
  let last = off;
  for (const x of up.result || []) {
    last = x.update_id + 1; const m = x.message; if (!m || String(m.chat.id) !== String(b.chat)) continue;
    const txt = m.text || m.caption || "";
    for (let u of txt.match(/https?:\/\/\S+/g) || []) {
      u = u.replace(/^http:/, "https:"); if (!ttHost(u)) continue;
      for (let i = 0; i < 4 && !soundId(u); i++) { const r = await fetch(u, { redirect: "manual" }).catch(() => null), l = r && r.headers.get("location"); if (!l) break; const n = new URL(l, u).href; if (!ttHost(n)) break; u = n; }
      const id = soundId(u); if (!id) { bad++; continue; }
      if (!list.some((s) => s.id === id)) { list.push({ id, title: txt.replace(/https?:\/\/\S+/g, "").trim().slice(0, 80), added: new Date().toISOString() }); added++; }
    }
  }
  if (added) await env.DB.put("ap:sounds", JSON.stringify(list));
  if (last !== off) await env.DB.put("ap:tgoff", String(last));
  if (added || bad) await tgAdmin(env, `🎵 Новых звуков: ${added}. Всего от тебя: ${list.length}.${bad ? ` Не понял ссылок: ${bad}, нужна ссылка именно на звук.` : ""}`, { disable_notification: true });
  return { ok: !!up.ok, added, bad, sounds: list };
}
const zerLive = (tt) => !!(tt && tt.id && tt.status !== "failed");
const POST_FORM = `<h1>Автопубликация в TikTok</h1>
<p><b>1.</b> Откройте <a href="https://zernio.com/dashboard/api-keys" target="_blank">API keys в Zernio</a>, нажмите <b>Create API key</b> и скопируйте ключ.</p>
<form method="post" style="display:grid;gap:14px;margin:20px 0"><label><b>2.</b> Вставьте его сюда<br><input name="key" required autocomplete="off" type="password" style="width:100%;font-size:18px;padding:10px"></label>
<button style="font-size:20px;padding:14px;background:#016030;color:#fff;border:0;border-radius:10px;cursor:pointer"><b>3.</b> Сохранить</button></form>`;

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
  // режим: telegram (по умолчанию, Босс выкладывает сам), auto (публикует Zernio, в Telegram только при сбое) или tiktok (черновик через API)
  const mode = (await env.DB.get("ap:mode")) || "telegram";
  let head;
  if (mode === "tiktok") {
    const j = await ttPost(env, "/v2/post/publish/content/init/", {
      post_info: { title: (item.title || "").slice(0, 89), description: caption },
      source_info: { source: "PULL_FROM_URL", photo_cover_index: 0, photo_images: urls },
      post_mode: "MEDIA_UPLOAD", media_type: "PHOTO" });
    const code = j.error && j.error.code;
    item.publish_id = j.data && j.data.publish_id;
    item.tiktok_error = code === "ok" ? undefined : `${code}: ${j.error && j.error.message}`;
    head = code === "ok" ? "✅ Черновик уже в TikTok: открой уведомление → «Опубликовать»." : null;
  }
  if (mode === "auto") {
    item.tt = await zerPost(env, origin, item).catch((e) => ({ status: "failed", error: String(e) }));
    await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY });
  }
  const b = await botCfg(env);
  let tg = { ok: false, description: "no bot/chat" };
  // Босс 22.12: опубликовалось само → в бот карусель не шлём (там только отчёт анализа); не вышло → шлём, чтобы слот не пропал
  if (b.token && b.chat && !(mode === "auto" && zerLive(item.tt))) {
    tg = item.png ? await tgFiles(env, b.token, b.chat, item)
      : await tgRaw(b.token, "sendMediaGroup", { chat_id: b.chat, media: urls.map((u) => ({ type: "photo", media: u })) });
    const slot = item.slot_local ? item.slot_local.slice(11) : "";
    head = head || `${mode === "auto" ? "⚠️ Сам опубликовать не смог, выложи вручную.\n" : ""}📲 Пост на ${slot} готов (${item.n} ${item.png ? "файлов" : "фото"} выше).\n1) Сохрани все ${item.png ? "файлы" : "фото"} в галерею.\n2) TikTok → + → Фото → выбери их по порядку.\n3) Вставь подпись из следующего сообщения → «Опубликовать».`;
    await tgRaw(b.token, "sendMessage", { chat_id: b.chat, text: head });
    await tgRaw(b.token, "sendMessage", { chat_id: b.chat, text: caption || "(без подписи)" });
  }
  item.status = item.publish_id ? "draft_sent" : tg.ok ? "sent_tg" : zerLive(item.tt) ? "published" : "failed";
  item.error = item.status === "failed" ? (item.tiktok_error || tg.description || "telegram error") : undefined;
  item.sent_at = new Date().toISOString();
  await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY });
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

// пост ушёл, но TikTok ещё обрабатывал: дочитать статус; если в итоге сбой, publish() делает ещё одну попытку, при неудаче карусель уходит в бот
async function settle(env, origin) {
  for (const key of await listQueue(env)) {
    const item = JSON.parse((await env.DB.get(key)) || "null");
    if (!item || item.status !== "published" || !item.tt || item.tt.status === "published" || Date.now() - Date.parse(item.slot) > 3 * 3600e3) continue;
    const tt = await zerPost(env, origin, { ...item, music: null }).catch(() => null); if (!tt) continue; // здесь только чтение: у item.tt есть id и он не failed
    item.tt = tt;
    if (tt.status === "failed") await publish(env, origin, key, item);
    else await env.DB.put(key, JSON.stringify(item), { expirationTtl: 60 * DAY });
  }
}

// ── Будильник (Durable Object, бесплатный план) ──────────────
// Помнит моменты слот, слот+4 мин, слот+12 мин. Все публикации (будильник, run-now, post-now) идут через один замок:
// если задача Claude и будильник сработают одновременно, второй пост не создастся.
const ORIGIN = "https://molodoy-autopilot.vesch-ua.workers.dev";
export class Ticker {
  constructor(state, env) { this.state = state; this.env = env; this.last = Promise.resolve(); }
  lock(fn) { const run = this.last.then(fn); this.last = run.catch(() => {}); return run; }
  async fetch(req) {
    const url = new URL(req.url);
    if (url.pathname !== "/alarm-at") return this.lock(() => handle(req, { ...this.env, TICK: null }));
    const slot = Number(url.searchParams.get("slot"));
    for (const m of [0, 4, 12]) { const t = Math.max(slot + m * 60e3, Date.now() + 1000); await this.state.storage.put("t:" + t, t); }
    await this.plan(); return new Response("ok");
  }
  async plan() { const next = Math.min(...(await this.state.storage.list({ prefix: "t:" })).values()); if (Number.isFinite(next)) await this.state.storage.setAlarm(next); }
  async alarm() {
    const due = [...(await this.state.storage.list({ prefix: "t:" }))].filter(([, t]) => t <= Date.now() + 1000);
    const origin = this.env.PUBLIC_ORIGIN || ORIGIN;
    await this.lock(async () => { await tick(this.env, origin); await settle(this.env, origin); }); // ошибка = Cloudflare повторит будильник сам
    for (const [k] of due) await this.state.storage.delete(k);
    await this.plan();
  }
}
const ticker = (env) => env.TICK.get(env.TICK.idFromName("ap"));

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

async function handle(req, env) {
    const url = new URL(req.url); const p = url.pathname;
    if (VERIFY[p]) return new Response(VERIFY[p]);
    if (p === "/") return html(HOME);
    if (p === "/privacy") return html(PRIVACY);
    if (p === "/terms") return html(TERMS);

    // картинки для TikTok и Telegram
    let m = p.match(/^\/m\/([\w-]+)\/(\d\d)\.(jpg|png)$/);
    if (m) {
      const b = await env.DB.get(imgKey(m[1], m[2], m[3]), "arrayBuffer");
      return b ? new Response(b, { headers: { "content-type": `image/${m[3] === "png" ? "png" : "jpeg"}`, "cache-control": "public, max-age=86400" } }) : new Response("not found", { status: 404 });
    }
    // файлы подтверждения домена/префикса TikTok (кладёт Claude или Босс через /api/file)
    const f = await env.DB.get(`ap:file:${p}`);
    if (f !== null) return new Response(f, { headers: { "content-type": "text/plain; charset=utf-8" } });

    // OAuth: Босс открывает /auth?key=… один раз
    if (p === "/setup-bot" || p === "/setup-bot/check") {
      const cur = JSON.parse((await env.DB.get("ap:bot")) || "null");
      if (p === "/setup-bot/check") {
        if (!cur || !cur.token) return html(BOT_FORM);
        if (!cur.chat) {
          const up = await tgRaw(cur.token, "getUpdates", { allowed_updates: ["message"] });
          const m = (up.result || []).map((u) => u.message).find((m) => m && m.text === `/start ${cur.code}`);
          if (!m) return html(`<h1>Почти готово</h1><p>Бот ещё не получил Start. Откройте <a href="https://t.me/${cur.username}?start=${cur.code}" target="_blank">@${cur.username}</a>, нажмите <b>Start</b> (Запустить) и потом <a href="/setup-bot/check">проверьте ещё раз</a>.</p>`);
          cur.chat = m.chat.id; await env.DB.put("ap:bot", JSON.stringify(cur));
          await tgRaw(cur.token, "sendMessage", { chat_id: cur.chat, text: "🤖 Автопилот «Молодой успех» на связи. Сюда будут приходить готовые карусели в 1:00, 12:00, 15:30, 19:00 и 22:00." });
        }
        return html(`<h1>Готово ✅</h1><p>Бот @${cur.username} подключён, в Telegram пришло первое сообщение. Страницу можно закрыть.</p>`);
      }
      if (req.method === "POST") {
        if (cur && cur.chat && !(await authed(url, env, req))) return html("<p>Бот уже подключён. Если нужно поменять, напишите Claude.</p>", 403);
        const token = String((await req.formData()).get("token") || "").trim();
        if (!/^\d+:[\w-]{20,}$/.test(token)) return html("<p>Похоже, вставлено не то. Ключ выглядит как 123456789:AAH… Вернитесь назад и вставьте ещё раз.</p>", 400);
        const me = await tgRaw(token, "getMe");
        if (!me.ok) return html("<p>Telegram не принял ключ. Скопируйте его из BotFather ещё раз.</p>", 400);
        const code = crypto.randomUUID().slice(0, 8);
        await env.DB.put("ap:bot", JSON.stringify({ token, username: me.result.username, code }));
        return html(`<h1>Ключ сохранён ✅</h1><p><b>5.</b> Откройте бота <a href="https://t.me/${me.result.username}?start=${code}" target="_blank" style="font-size:20px">@${me.result.username}</a> и нажмите <b>Start</b> (Запустить).</p><p><b>6.</b> Затем нажмите: <a href="/setup-bot/check" style="font-size:20px">Проверить</a></p>`);
      }
      if (cur && cur.chat) return html(`<h1>Бот @${cur.username} уже подключён ✅</h1>`);
      return html(BOT_FORM);
    }
    if (p === "/setup-post") {
      if (req.method !== "POST") return html(POST_FORM);
      const key = String((await req.formData()).get("key") || "").trim();
      if (!/^[\w-]{16,}$/.test(key)) return html("<p>Похоже, вставлено не то. Вернитесь назад и вставьте ключ ещё раз.</p>", 400);
      const a = await zerAccount(key); // чужой ключ не пройдёт: в нём нет TikTok @molodoy.uspeh
      if (a.error) return html(`<p>Не получилось: ${a.error}. Проверьте, что TikTok подключён в Zernio, и вставьте ключ ещё раз.</p>`, 400);
      await env.DB.put("ap:zer", JSON.stringify({ key, account: a.account }));
      return html("<h1>Готово ✅</h1><p>Ключ сохранён, TikTok @molodoy.uspeh найден. Напишите Claude «готово».</p>");
    }
    if (p === "/setup") {
      const done = await ttCfg(env);
      if (req.method === "POST") {
        if (done && !(await authed(url, env, req))) return html("<p>Ключи уже сохранены. Если нужно поменять, напишите Claude.</p>", 403);
        const fd = await req.formData(); const key = String(fd.get("key") || "").trim(), secret = String(fd.get("secret") || "").trim();
        if (!/^[\w-]{8,}$/.test(key) || !/^[\w-]{8,}$/.test(secret)) return html("<p>Похоже, вставлено не то. Вернитесь назад и вставьте ещё раз.</p>", 400);
        await env.DB.put("ap:cfg", JSON.stringify({ key, secret, at: new Date().toISOString() }));
        return oauthRedirect(env, url.origin);
      }
      if (done) return html(`<h1>Ключи уже сохранены ✅</h1><p><a href="/connect">Войти в TikTok</a></p>`);
      return html(SETUP);
    }
    // вход в TikTok: /connect работает, пока токена нет; потом нужна разовая ссылка из /api/connect-link
    if (p === "/auth" || p === "/connect") {
      const once = url.searchParams.get("t");
      const okOnce = once && (await env.DB.get(`ap:once:${once}`));
      const has = await env.DB.get("ap:tt:token");
      if (!has || okOnce || (await authed(url, env))) { if (okOnce) await env.DB.delete(`ap:once:${once}`); return oauthRedirect(env, url.origin); }
      return html("<p>TikTok уже подключён. Попросите у Claude новую ссылку для входа.</p>", 403);
    }
    if (p === "/callback") {
      const state = url.searchParams.get("state");
      if (!state || !(await env.DB.get(`ap:oauth:${state}`))) return html("<p>Ссылка устарела, открой /auth ещё раз.</p>", 400);
      const c = await ttCfg(env); if (!c) return html("<p>Нет ключей, откройте /setup.</p>", 400);
      const r = await fetch(`${TT}/v2/oauth/token/`, { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ client_key: c.key, client_secret: c.secret, code: url.searchParams.get("code") || "", grant_type: "authorization_code", redirect_uri: `${url.origin}/callback` }) });
      const j = await r.json();
      if (!j.access_token) return html(`<p>TikTok не дал доступ: ${JSON.stringify(j)}</p>`, 400);
      await saveToken(env, j);
      return html(`<h1>Готово ✅</h1><p>TikTok подключён (права: ${j.scope}). Эту страницу можно закрыть.</p>`);
    }

    // API для утренней задачи Claude (ключ AP_SECRET)
    if (p.startsWith("/api/")) {
      if (!(await authed(url, env, req))) return json({ error: "forbidden" }, 403);
      if (p === "/api/connect-link" && req.method === "POST") {
        const t = crypto.randomUUID(); await env.DB.put(`ap:once:${t}`, "1", { expirationTtl: 3 * 3600 });
        return json({ ok: true, url: `${url.origin}/connect?t=${t}` });
      }
      if (p === "/api/img" && req.method === "PUT") {
        const id = url.searchParams.get("id"), n = url.searchParams.get("n"), ext = url.searchParams.get("ext") || "jpg";
        if (!/^[\w-]+$/.test(id || "") || !/^\d\d$/.test(n || "") || !["jpg", "png"].includes(ext)) return json({ error: "bad id/n/ext" }, 400);
        await env.DB.put(imgKey(id, n, ext), await req.arrayBuffer(), { expirationTtl: 5 * DAY });
        return json({ ok: true, url: `${url.origin}/m/${id}/${n}.${ext}` });
      }
      if (p === "/api/queue" && req.method === "POST") {
        const it = await req.json();
        if (!it.id || !it.slot || !it.n) return json({ error: "need id, slot (UTC ISO), n" }, 400);
        const key = `ap:q:${new Date(it.slot).toISOString()}`;
        const old = JSON.parse((await env.DB.get(key)) || "null");
        if (old && old.status !== "queued") return json({ error: "slot already used", old }, 409);
        await env.DB.put(key, JSON.stringify({ ...it, slot: new Date(it.slot).toISOString(), status: "queued" }), { expirationTtl: 60 * DAY });
        if (env.TICK) await ticker(env).fetch("https://ticker/alarm-at?slot=" + Date.parse(it.slot));
        return json({ ok: true, key, alarm: !!env.TICK });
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
        return json({ now: new Date().toISOString(), tt_keys: !!(await ttCfg(env)), tiktok: t ? { open_id: t.open_id, scope: t.scope, refresh_expires_at: t.refresh_expires_at } : null,
          telegram: await (async () => { const b = await botCfg(env); return { bot: b.username || (b.token ? "secret" : null), chat: !!b.chat }; })(),
          autopost: !!(await env.DB.get("ap:zer")), alarm: !!env.TICK, mode: (await env.DB.get("ap:mode")) || "telegram", items });
      }
      if (p === "/api/stats") return json(await stats(env));
      if (p === "/api/run-now" && req.method === "POST") { await tick(env, url.origin); return json({ ok: true }); }
      if (p === "/api/bot-rebind" && req.method === "POST") {
        const cur = JSON.parse((await env.DB.get("ap:bot")) || "null"); if (!cur || !cur.token) return json({ error: "no bot" }, 404);
        cur.code = crypto.randomUUID().slice(0, 8); delete cur.chat; await env.DB.put("ap:bot", JSON.stringify(cur));
        return json({ ok: true, start: `https://t.me/${cur.username}?start=${cur.code}`, check: `${url.origin}/setup-bot/check` });
      }
      if (p === "/api/mode" && req.method === "POST") {
        const m = url.searchParams.get("mode"); if (!["telegram", "tiktok", "auto"].includes(m)) return json({ error: "mode" }, 400);
        await env.DB.put("ap:mode", m); return json({ ok: true, mode: m });
      }
      // опубликовать в TikTok карусель из очереди по id (или обновить статус уже отправленной). &tg=1: ещё одна попытка, а если снова сбой, карусель уходит Боссу в бот
      if (p === "/api/post-now" && req.method === "POST") {
        const id = url.searchParams.get("id");
        for (const k of await listQueue(env)) {
          const it = JSON.parse((await env.DB.get(k)) || "null"); if (!it || it.id !== id) continue;
          if (url.searchParams.get("tg")) { await publish(env, url.origin, k, it); return json({ ok: it.status !== "failed", status: it.status, tt: it.tt }); }
          it.tt = await zerPost(env, url.origin, it); if (zerLive(it.tt)) it.status = "published"; await env.DB.put(k, JSON.stringify(it), { expirationTtl: 60 * DAY });
          return json({ ok: zerLive(it.tt), tt: it.tt });
        }
        return json({ error: "no item" }, 404);
      }
      // короткий текст Боссу в тот же бот (отчёт 04:00): {text, silent}; длинный режется на части до 4000
      if (p === "/api/notify" && req.method === "POST") {
        const body = (await req.json().catch(() => ({}))) || {}; const text = String(body.text || "").trim();
        if (!text) return json({ error: "need text" }, 400);
        const parts = []; let rest = text;
        while (rest.length > 4000) { let cut = rest.lastIndexOf("\n", 4000); if (cut < 1000) cut = 4000; parts.push(rest.slice(0, cut)); rest = rest.slice(cut).replace(/^\n+/, ""); }
        parts.push(rest);
        const res = []; for (const t of parts) res.push(await tgAdmin(env, t, { disable_notification: !!body.silent }));
        return json({ ok: res.every((r) => r.ok), parts: parts.length, error: (res.find((r) => !r.ok) || {}).description });
      }
      if (p === "/api/sounds" && req.method === "POST") return json(await soundSync(env));
      if (p === "/api/test-tg" && req.method === "POST") return json(await tgAdmin(env, "🤖 Автопилот на связи."));
      return json({ error: "unknown" }, 404);
    }
    return new Response("not found", { status: 404 });
}

export default {
  async fetch(req, env) {
    const p = new URL(req.url).pathname;
    // публикация только через замок будильника; ключ проверяет handle()
    if (env.TICK && req.method === "POST" && (p === "/api/run-now" || p === "/api/post-now")) return ticker(env).fetch(req);
    return handle(req, env);
  },

  async scheduled(event, env, ctx) {
    const origin = env.PUBLIC_ORIGIN; // https://<имя>.<поддомен>.workers.dev
    ctx.waitUntil(tick(env, origin));
  },
};
