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
  welcome: (price, titles) =>
    `<b>Привіт! Це бот курсу «Вірусні TikTok-каруселі з Claude Code»</b>\n\n` +
    `Всередині 4 відеоуроки:\n` +
    titles.map((t, i) => `${i + 1}. ${t}`).join("\n") + `\n\n` +
    `Ціна: <b>${price} грн</b>. Оплата Apple Pay або карткою.`,
  buyButton: "💳 Купити курс",
  supportButton: "💬 Підтримка",
  pay: (price, code) =>
    `<b>Оплата курсу: ${price} грн</b>\n\n` +
    `1. Натисни «Оплатити» нижче, відкриється банка monobank.\n` +
    `2. Введи суму <b>${price}</b> грн.\n` +
    `3. У полі «Коментар» напиши код: <code>${code}</code>\n` +
    `4. Оплати через Apple Pay або карткою.\n\n` +
    `Уроки прийдуть сюди автоматично протягом 1–2 хвилин після оплати.`,
  payButton: "Оплатити",
  paidButton: "✅ Я оплатив",
  checking:
    "Платіж поки не бачу. Зазвичай він з'являється за 1–2 хвилини. " +
    "Якщо забув вказати код у коментарі, не хвилюйся: я передав оплату на ручну перевірку.",
  underpaid: (got, price) =>
    `Надійшло ${got} грн, а курс коштує ${price} грн. Доплати різницю з тим самим кодом у коментарі.`,
  thanks:
    "<b>Дякуємо за покупку! 🔥</b>\n\nОсь твої уроки. Посилання тільки для тебе, не діліться ними.",
  lessonTitles: ["Урок 1", "Урок 2", "Урок 3", "Урок: Claude Code з нуля"],
  alreadyPaid: "Ти вже купив курс. Ось уроки ще раз 👇",
  declined:
    "Оплату не знайшли. Якщо ти платив, натисни «Підтримка» і напиши код та час оплати.",
};

// ───────────────────────── утилиты ─────────────────────────
const json = (o, s = 200) =>
  new Response(JSON.stringify(o, null, 2), {
    status: s,
    headers: { "content-type": "application/json; charset=utf-8" },
  });

const price = (env) => Number(env.PRICE || 280);
// Названия уроков можно переопределить переменными LESSON_1_TITLE … LESSON_4_TITLE
const titles = (env) =>
  TEXTS.lessonTitles.map((t, i) => env[`LESSON_${i + 1}_TITLE`] || t);
const lessons = (env) =>
  [env.LESSON_1, env.LESSON_2, env.LESSON_3, env.LESSON_4].filter(Boolean);
// Админ задаётся ником (ADMIN_USERNAME, без @). Его chat id бот запоминает при первом /start.
const supportRow = (env) =>
  env.ADMIN_USERNAME
    ? [[{ text: TEXTS.supportButton, url: `https://t.me/${env.ADMIN_USERNAME.replace(/^@/, "")}` }]]
    : [];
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
    { text: titles(env)[i] || `Урок ${i + 1}`, url },
  ]);
  const links = list
    .map((url, i) => `${i + 1}. ${titles(env)[i] || `Урок ${i + 1}`}: ${url}`)
    .join("\n");
  await send(env, chatId, `${repeat ? TEXTS.alreadyPaid : TEXTS.thanks}\n\n${links}`, {
    reply_markup: { inline_keyboard: [...rows, ...supportRow(env)] },
  });
}

async function markPaid(env, chatId, note) {
  if (await env.DB.get(`paid:${chatId}`)) return false;
  await env.DB.put(`paid:${chatId}`, JSON.stringify({ at: Date.now(), note }));
  const n = Number((await env.DB.get("stats:paid")) || 0) + 1;
  await env.DB.put("stats:paid", String(n));
  await deliver(env, chatId);
  await notifyAdmin(env, `💰 Продаж №${n}: ${esc(note)}\nПокупець: <code>${chatId}</code>`);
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
        `⚠️ Надходження без коду: <b>${uah} грн</b>\n${esc(item.description)}\n` +
          `Коментар: ${esc(item.comment) || "немає"}\n\n` +
          `Видати доступ вручну: <code>/give ID</code> (ID прийде, коли покупець натисне «Я оплатив»).`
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
      await send(env, chatId, "👑 Ти адмін. Сюди приходитимуть продажі.\nКоманди: /stats, /give ID\nНадішли фото, щоб зробити його обкладинкою привітання.");
    }
    if (msg.photo?.length) {
      const fileId = msg.photo[msg.photo.length - 1].file_id;
      await env.DB.put("welcome:photo", fileId);
      return send(env, chatId, "🖼 Обкладинку привітання збережено. Напиши /start, щоб перевірити.");
    }
    const give = text.match(/^\/give\s+(-?\d+)/);
    if (give) {
      const ok = await markPaid(env, give[1], "видано вручну");
      return send(env, chatId, ok ? "Готово, уроки надіслано." : "Він уже отримав уроки.");
    }
    if (text === "/stats") {
      const n = (await env.DB.get("stats:paid")) || 0;
      return send(env, chatId, `Продажів: <b>${n}</b> × ${price(env)} грн = ${n * price(env)} грн`);
    }
  }

  if (await env.DB.get(`paid:${chatId}`)) return deliver(env, chatId, { repeat: true });

  const markup = {
    inline_keyboard: [[{ text: TEXTS.buyButton, callback_data: "buy" }], ...supportRow(env)],
  };
  const photo = env.WELCOME_PHOTO || (await env.DB.get("welcome:photo"));
  if (photo)
    return tg(env, "sendPhoto", {
      chat_id: chatId,
      photo,
      caption: TEXTS.welcome(price(env), titles(env)),
      parse_mode: "HTML",
      reply_markup: markup,
    });
  return send(env, chatId, TEXTS.welcome(price(env), titles(env)), { reply_markup: markup });
}

async function onCallback(env, cq) {
  const chatId = cq.message.chat.id;
  const data = cq.data || "";
  await tg(env, "answerCallbackQuery", { callback_query_id: cq.id });

  if (data === "buy") {
    if (await env.DB.get(`paid:${chatId}`)) return deliver(env, chatId, { repeat: true });
    const code = await getOrCreateCode(env, chatId);
    return send(env, chatId, TEXTS.pay(price(env), code), {
      reply_markup: {
        inline_keyboard: [
          [{ text: TEXTS.payButton, url: env.JAR_URL }],
          [{ text: TEXTS.paidButton, callback_data: "paid" }],
          ...supportRow(env),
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
        `🔎 Натиснув «Я оплатив», але платіж з кодом не знайдено.\n${who}\nID: <code>${chatId}</code>, код: <code>${code}</code>\n` +
          `Перевір банку в monobank.`,
        {
          reply_markup: {
            inline_keyboard: [
              [
                { text: "✅ Видати доступ", callback_data: `grant:${chatId}` },
                { text: "❌ Оплати немає", callback_data: `deny:${chatId}` },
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
      const ok = await markPaid(env, target, "видано вручну");
      return tg(env, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: cq.message.message_id,
        reply_markup: { inline_keyboard: [[{ text: ok ? "✅ Видано" : "Доступ уже був", callback_data: "noop" }]] },
      });
    }
    if (act === "deny") {
      await send(env, target, TEXTS.declined);
      return tg(env, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: cq.message.message_id,
        reply_markup: { inline_keyboard: [[{ text: "❌ Відхилено", callback_data: "noop" }]] },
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
          link: "https://send.monobank.ua/" + (String(j.sendId).startsWith("jar/") ? j.sendId : "jar/" + j.sendId),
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

    return new Response("Бот працює 👍");
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(pollStatement(env));
  },
};
