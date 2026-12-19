// Telegram-бот продажи курса «Молодой успех».
// Оплата: банка monobank (личный API mono), хостинг: Cloudflare Workers + KV.
//
// Маршруты:
//   POST /tg/<SECRET>     – обновления Telegram (webhook)
//   GET|POST /mono/<SECRET> – вебхук monobank о новых поступлениях
//   GET  /setup?key=<SECRET> – один раз: подключить вебхуки и показать банки
// Cron (каждые 2 минуты): страховочная проверка выписки банки.

// ───────────────────────── ТЕКСТЫ (меняй тут) ─────────────────────────
const TEXTS = {
  welcome: (price) =>
    `<b>Привет! Это бот курса «Вирусные TikTok-карусели с Claude Code»</b>\n\n` +
    `Внутри 4 видеоурока:\n` +
    `1. Урок 1\n2. Урок 2\n3. Урок 3\n4. Claude Code с нуля\n\n` +
    `Цена: <b>${price} грн</b>. Оплата Apple Pay или картой.`,
  buyButton: "💳 Купить курс",
  pay: (price, code, jarUrl) =>
    `<b>Оплата курса: ${price} грн</b>\n\n` +
    `1. Нажми «Оплатить» ниже, откроется банка monobank.\n` +
    `2. Введи сумму <b>${price}</b> грн.\n` +
    `3. В поле «Комментарий» напиши код: <code>${code}</code>\n` +
    `4. Оплати через Apple Pay или картой.\n\n` +
    `Уроки придут сюда автоматически в течение 1–2 минут после оплаты.`,
  payButton: "Оплатить",
  paidButton: "✅ Я оплатил",
  checking:
    "Платёж пока не вижу. Обычно он появляется за 1–2 минуты. " +
    "Если забыл указать код в комментарии, не переживай: я передал оплату на ручную проверку.",
  underpaid: (got, price) =>
    `Пришло ${got} грн, а курс стоит ${price} грн. Доплати разницу с тем же кодом в комментарии.`,
  thanks:
    "<b>Спасибо за покупку! 🔥</b>\n\nВот твои уроки. Ссылки только для тебя, не делись ими.",
  lessonTitles: ["Урок 1", "Урок 2", "Урок 3", "Урок: Claude Code с нуля"],
  alreadyPaid: "Ты уже купил курс. Вот уроки ещё раз 👇",
  declined:
    "Оплату не нашли. Если ты платил, напиши код и время оплаты сюда в чат, разберёмся.",
};

// ───────────────────────── утилиты ─────────────────────────
const json = (o, s = 200) =>
  new Response(JSON.stringify(o, null, 2), {
    status: s,
    headers: { "content-type": "application/json; charset=utf-8" },
  });

const price = (env) => Number(env.PRICE || 280);
const lessons = (env) =>
  [env.LESSON_1, env.LESSON_2, env.LESSON_3, env.LESSON_4].filter(Boolean);
// Админ задаётся ником (ADMIN_USERNAME, без @). Его chat id бот запоминает при первом /start.
const isAdminUser = (env, from) =>
  !!from?.username && !!env.ADMIN_USERNAME &&
  from.username.toLowerCase() === env.ADMIN_USERNAME.replace(/^@/, "").toLowerCase();
async function adminId(env) {
  return env.ADMIN_ID || (await env.DB.get("admin:chat"));
}
async function notifyAdmin(env, text, extra) {
  const id = await adminId(env);
  if (id) await send(env, id, text, extra);
}

async function tg(env, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  return r.json().catch(() => ({}));
}

const send = (env, chat_id, text, extra = {}) =>
  tg(env, "sendMessage", {
    chat_id,
    text,
    parse_mode: "HTML",
    disable_web_page_preview: true,
    ...extra,
  });

const esc = (s) =>
  String(s ?? "").replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);

// ───────────────────────── заказы ─────────────────────────
async function getOrCreateCode(env, chatId) {
  const existing = await env.DB.get(`user:${chatId}`);
  if (existing) return existing;
  for (let i = 0; i < 20; i++) {
    const code = String(10000 + Math.floor(Math.random() * 90000));
    if (!(await env.DB.get(`order:${code}`))) {
      await env.DB.put(`order:${code}`, String(chatId));
      await env.DB.put(`user:${chatId}`, code);
      return code;
    }
  }
  throw new Error("no free code");
}

async function deliver(env, chatId, { repeat = false } = {}) {
  const list = lessons(env);
  const rows = list.map((url, i) => [
    { text: TEXTS.lessonTitles[i] || `Урок ${i + 1}`, url },
  ]);
  const links = list
    .map((url, i) => `${i + 1}. ${TEXTS.lessonTitles[i] || `Урок ${i + 1}`}: ${url}`)
    .join("\n");
  await send(env, chatId, `${repeat ? TEXTS.alreadyPaid : TEXTS.thanks}\n\n${links}`, {
    reply_markup: { inline_keyboard: rows },
  });
}

async function markPaid(env, chatId, note) {
  if (await env.DB.get(`paid:${chatId}`)) return false;
  await env.DB.put(`paid:${chatId}`, JSON.stringify({ at: Date.now(), note }));
  const n = Number((await env.DB.get("stats:paid")) || 0) + 1;
  await env.DB.put("stats:paid", String(n));
  await deliver(env, chatId);
  await notifyAdmin(env, `💰 Продажа №${n}: ${esc(note)}\nПокупатель: <code>${chatId}</code>`);
  return true;
}

// ───────────────────────── платежи mono ─────────────────────────
async function handlePayment(env, item) {
  if (!item || !item.id || item.amount <= 0) return "skip";
  if (await env.DB.get(`tx:${item.id}`)) return "dup";
  await env.DB.put(`tx:${item.id}`, "1", { expirationTtl: 60 * 60 * 24 * 40 });

  const uah = item.amount / 100;
  const text = `${item.comment || ""} ${item.description || ""}`;
  const codes = text.match(/\d{5}/g) || [];
  let chatId = null;
  let code = null;
  for (const c of codes) {
    const id = await env.DB.get(`order:${c}`);
    if (id) {
      chatId = id;
      code = c;
      break;
    }
  }

  if (!chatId) {
    await notifyAdmin(
        env,
        `⚠️ Поступление без кода: <b>${uah} грн</b>\n${esc(item.description)}\n` +
          `Комментарий: ${esc(item.comment) || "нет"}\n\n` +
          `Выдать доступ вручную: <code>/give ID</code> (ID придёт, когда покупатель нажмёт «Я оплатил»).`
      );
    return "unmatched";
  }

  // учитываем доплаты по одному коду
  const sum = Number((await env.DB.get(`sum:${code}`)) || 0) + item.amount;
  await env.DB.put(`sum:${code}`, String(sum));
  if (sum >= price(env) * 100) {
    await markPaid(env, chatId, `${sum / 100} грн, код ${code}`);
    return "paid";
  }
  await send(env, chatId, TEXTS.underpaid(sum / 100, price(env)));
  return "underpaid";
}

async function pollStatement(env, force = false) {
  if (!env.MONO_TOKEN || !env.JAR_ID) return "not configured";
  const last = Number((await env.DB.get("mono:lastpoll")) || 0);
  if (Date.now() - last < 61_000) return "rate-limited"; // mono: 1 запрос в 60 с
  if (!force && Date.now() - last < 110_000) return "too soon";
  await env.DB.put("mono:lastpoll", String(Date.now()));
  const from = Math.floor(Date.now() / 1000) - 6 * 3600;
  const r = await fetch(`https://api.monobank.ua/personal/statement/${env.JAR_ID}/${from}`, {
    headers: { "X-Token": env.MONO_TOKEN },
  });
  if (!r.ok) return `mono ${r.status}`;
  const items = await r.json();
  for (const it of items) await handlePayment(env, it);
  return `ok ${items.length}`;
}

// ───────────────────────── Telegram ─────────────────────────
async function onMessage(env, msg) {
  const chatId = msg.chat.id;
  const text = (msg.text || "").trim();

  if (isAdminUser(env, msg.from)) {
    if ((await env.DB.get("admin:chat")) !== String(chatId)) {
      await env.DB.put("admin:chat", String(chatId));
      await send(env, chatId, "👑 Ты админ. Сюда будут приходить продажи.\nКоманды: /stats, /give ID");
    }
    const give = text.match(/^\/give\s+(-?\d+)/);
    if (give) {
      const ok = await markPaid(env, give[1], "выдано вручную");
      return send(env, chatId, ok ? "Готово, уроки отправлены." : "Он уже получил уроки.");
    }
    if (text === "/stats") {
      const n = (await env.DB.get("stats:paid")) || 0;
      return send(env, chatId, `Продаж: <b>${n}</b> × ${price(env)} грн = ${n * price(env)} грн`);
    }
  }

  if (await env.DB.get(`paid:${chatId}`)) return deliver(env, chatId, { repeat: true });

  const markup = { inline_keyboard: [[{ text: TEXTS.buyButton, callback_data: "buy" }]] };
  if (env.WELCOME_PHOTO)
    return tg(env, "sendPhoto", {
      chat_id: chatId,
      photo: env.WELCOME_PHOTO,
      caption: TEXTS.welcome(price(env)),
      parse_mode: "HTML",
      reply_markup: markup,
    });
  return send(env, chatId, TEXTS.welcome(price(env)), { reply_markup: markup });
}

async function onCallback(env, cq) {
  const chatId = cq.message.chat.id;
  const data = cq.data || "";
  await tg(env, "answerCallbackQuery", { callback_query_id: cq.id });

  if (data === "buy") {
    if (await env.DB.get(`paid:${chatId}`)) return deliver(env, chatId, { repeat: true });
    const code = await getOrCreateCode(env, chatId);
    return send(env, chatId, TEXTS.pay(price(env), code, env.JAR_URL), {
      reply_markup: {
        inline_keyboard: [
          [{ text: TEXTS.payButton, url: env.JAR_URL }],
          [{ text: TEXTS.paidButton, callback_data: "paid" }],
        ],
      },
    });
  }

  if (data === "paid") {
    if (await env.DB.get(`paid:${chatId}`)) return deliver(env, chatId, { repeat: true });
    await pollStatement(env, true);
    if (await env.DB.get(`paid:${chatId}`)) return;
    await send(env, chatId, TEXTS.checking);
    const asked = await env.DB.get(`asked:${chatId}`);
    if (!asked) {
      await env.DB.put(`asked:${chatId}`, "1", { expirationTtl: 600 });
      const code = await env.DB.get(`user:${chatId}`);
      const u = cq.from || {};
      const who = esc([u.first_name, u.last_name].filter(Boolean).join(" ")) +
        (u.username ? ` @${esc(u.username)}` : "");
      await notifyAdmin(
        env,
        `🔎 Нажал «Я оплатил», но платёж с кодом не найден.\n${who}\nID: <code>${chatId}</code>, код: <code>${code}</code>\n` +
          `Проверь банку в monobank.`,
        {
          reply_markup: {
            inline_keyboard: [
              [
                { text: "✅ Выдать доступ", callback_data: `grant:${chatId}` },
                { text: "❌ Оплаты нет", callback_data: `deny:${chatId}` },
              ],
            ],
          },
        }
      );
    }
    return;
  }

  if (isAdminUser(env, cq.from)) {
    const [act, target] = data.split(":");
    if (act === "grant") {
      const ok = await markPaid(env, target, "выдано вручную");
      return tg(env, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: cq.message.message_id,
        reply_markup: { inline_keyboard: [[{ text: ok ? "✅ Выдано" : "Уже был доступ", callback_data: "noop" }]] },
      });
    }
    if (act === "deny") {
      await send(env, target, TEXTS.declined);
      return tg(env, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: cq.message.message_id,
        reply_markup: { inline_keyboard: [[{ text: "❌ Отклонено", callback_data: "noop" }]] },
      });
    }
  }
}

// ───────────────────────── вход ─────────────────────────
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const secret = env.SECRET;
    if (!secret) return new Response("SECRET не задан", { status: 500 });

    if (url.pathname === `/tg/${secret}` && request.method === "POST") {
      if (request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== secret)
        return new Response("forbidden", { status: 403 });
      const upd = await request.json();
      try {
        if (upd.message) await onMessage(env, upd.message);
        else if (upd.callback_query) await onCallback(env, upd.callback_query);
      } catch (e) {
        console.error(e);
      }
      return new Response("ok");
    }

    if (url.pathname === `/mono/${secret}`) {
      if (request.method !== "POST") return new Response("ok"); // mono проверяет адрес GET-запросом
      const body = await request.json().catch(() => ({}));
      if (body.type === "StatementItem" && body.data?.account === env.JAR_ID)
        ctx.waitUntil(handlePayment(env, body.data.statementItem));
      return new Response("ok");
    }

    if (url.pathname === "/setup" && url.searchParams.get("key") === secret) {
      const base = `${url.origin}`;
      const out = {};
      out.telegram = await tg(env, "setWebhook", {
        url: `${base}/tg/${secret}`,
        secret_token: secret,
        allowed_updates: ["message", "callback_query"],
      });
      if (env.MONO_TOKEN) {
        const info = await fetch("https://api.monobank.ua/personal/client-info", {
          headers: { "X-Token": env.MONO_TOKEN },
        }).then((r) => r.json()).catch((e) => ({ error: String(e) }));
        out.jars = (info.jars || []).map((j) => ({
          JAR_ID: j.id,
          title: j.title,
          link: `https://send.monobank.ua/jar/${j.sendId}`,
          balance: j.balance / 100,
        }));
        if (env.JAR_ID) {
          const r = await fetch("https://api.monobank.ua/personal/webhook", {
            method: "POST",
            headers: { "X-Token": env.MONO_TOKEN, "content-type": "application/json" },
            body: JSON.stringify({ webHookUrl: `${base}/mono/${secret}` }),
          });
          out.monoWebhook = r.status === 200 ? "ok" : `ошибка ${r.status}: ${await r.text()}`;
        } else out.monoWebhook = "сначала впиши JAR_ID из списка jars и открой /setup ещё раз";
      }
      out.check = {
        PRICE: price(env),
        lessons: lessons(env).length,
        ADMIN_USERNAME: env.ADMIN_USERNAME || "не задан",
        adminLinked: (await adminId(env)) ? "да" : "нет: напиши боту /start со своего аккаунта",
        JAR_URL: env.JAR_URL || "не задан",
      };
      return json(out);
    }

    return new Response("Бот работает 👍");
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(pollStatement(env));
  },
};
