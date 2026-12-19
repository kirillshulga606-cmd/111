// Проверка логики бота без интернета: подменяем fetch, Telegram и KV.
import assert from "node:assert/strict";
import worker from "../src/worker.js";

const kv = new Map();
const DB = {
  get: async (k) => (kv.has(k) ? kv.get(k) : null),
  put: async (k, v) => void kv.set(k, String(v)),
};
const sent = [];
let statement = [];
globalThis.fetch = async (url, opts = {}) => {
  url = String(url);
  if (url.includes("api.telegram.org")) {
    sent.push({ method: url.split("/").pop(), body: JSON.parse(opts.body) });
    return new Response(JSON.stringify({ ok: true }));
  }
  if (url.includes("/personal/statement/")) return new Response(JSON.stringify(statement));
  throw new Error("unexpected fetch " + url);
};

const env = {
  DB, SECRET: "s3cret", BOT_TOKEN: "t", MONO_TOKEN: "m", JAR_ID: "JAR", PRICE: "280",
  JAR_URL: "https://send.monobank.ua/jar/abc", ADMIN_USERNAME: "@Buenos_Dias007",
  LESSON_1: "https://youtu.be/1", LESSON_2: "https://youtu.be/2",
  LESSON_3: "https://youtu.be/3", LESSON_4: "https://youtu.be/4",
};
const waits = [];
const ctx = { waitUntil: (p) => waits.push(p) };
const flush = async () => { await Promise.all(waits.splice(0)); };

const tgReq = (upd, secret = "s3cret") =>
  worker.fetch(new Request("https://bot.example/tg/s3cret", {
    method: "POST",
    headers: { "X-Telegram-Bot-Api-Secret-Token": secret },
    body: JSON.stringify(upd),
  }), env, ctx);
const monoReq = (item, account = "JAR") =>
  worker.fetch(new Request("https://bot.example/mono/s3cret", {
    method: "POST",
    body: JSON.stringify({ type: "StatementItem", data: { account, statementItem: item } }),
  }), env, ctx);
const msg = (id, text, username) => ({ message: { chat: { id }, from: { id, username }, text } });
const cb = (id, data, username) => ({
  callback_query: { id: "q", data, from: { id, username }, message: { chat: { id }, message_id: 1 } },
});
const last = (chat) => [...sent].reverse().find((m) => String(m.body.chat_id) === String(chat));

// 0. чужой секрет отклоняется
assert.equal((await tgReq(msg(1, "/start"), "bad")).status, 403);

// 1. админ пишет /start и становится админом
await tgReq(msg(777, "/start", "buenos_dias007"));
assert.equal(kv.get("admin:chat"), "777");

// 2. покупатель: /start → кнопка «Купить»
await tgReq(msg(100, "/start", "buyer"));
assert.equal(last(100).body.reply_markup.inline_keyboard[0][0].callback_data, "buy");

// 3. «Купить» → код и ссылка на банку
await tgReq(cb(100, "buy"));
const code = kv.get("user:100");
assert.match(code, /^\d{5}$/);
assert.ok(last(100).body.text.includes(code));
assert.equal(last(100).body.reply_markup.inline_keyboard[0][0].url, env.JAR_URL);

// 4. платёж от другой банки игнорируется
await monoReq({ id: "x0", amount: 28000, comment: code }, "OTHER");
await flush();
assert.equal(kv.get("paid:100"), undefined);

// 5. недоплата 100 грн → доступа нет
await monoReq({ id: "t1", amount: 10000, comment: `код ${code}` });
await flush();
assert.equal(kv.get("paid:100"), undefined);
assert.ok(last(100).body.text.includes("Доплати"));

// 6. повтор того же платежа не считается дважды
await monoReq({ id: "t1", amount: 10000, comment: code });
await flush();
assert.equal(kv.get(`sum:${code}`), "10000");

// 7. доплата 180 грн → уроки + уведомление админу
await monoReq({ id: "t2", amount: 18000, comment: code });
await flush();
assert.ok(kv.get("paid:100"));
const delivered = last(100).body;
assert.ok(delivered.text.includes("Дякуємо"));
assert.equal(delivered.reply_markup.inline_keyboard.length, 5);
assert.ok(last(777).body.text.includes("Продаж №1"));

// 8. повторный /start у оплатившего → уроки снова, без новой продажи
await tgReq(msg(100, "/start"));
assert.ok(last(100).body.text.includes("вже купив"));
assert.equal(kv.get("stats:paid"), "1");

// 9. второй покупатель забыл код: «Я оплатил» → админу кнопки, админ выдаёт
await tgReq(cb(200, "buy"));
statement = [{ id: "t3", amount: 28000, comment: "", description: "Від: Іван" }];
await tgReq(cb(200, "paid", "ivan"));
assert.equal(kv.get("paid:200"), undefined);
const ask = [...sent].reverse().find((m) => String(m.body.chat_id) === "777" && m.body.reply_markup);
assert.equal(ask.body.reply_markup.inline_keyboard[0][0].callback_data, "grant:200");
// не-админ не может нажать «выдать»
await tgReq(cb(300, "grant:200", "hacker"));
assert.equal(kv.get("paid:200"), undefined);
await tgReq(cb(777, "grant:200", "Buenos_Dias007"));
assert.ok(kv.get("paid:200"));

// 10. /stats у админа
await tgReq(msg(777, "/stats", "buenos_dias007"));
assert.ok(last(777).body.text.includes("Продажів: <b>2</b>"));

// 11. оплата с кодом, найденная cron-проверкой выписки
await tgReq(cb(400, "buy"));
const code4 = kv.get("user:400");
statement = [{ id: "t4", amount: 28000, comment: code4 }];
kv.set("mono:lastpoll", "0");
await worker.scheduled({}, env, ctx);
await flush();
assert.ok(kv.get("paid:400"));

console.log("Все 11 проверок прошли ✅");

// 12. админ шлёт фото → оно становится обложкой приветствия
await tgReq({ message: { chat: { id: 777 }, from: { id: 777, username: "Buenos_Dias007" }, photo: [{ file_id: "small" }, { file_id: "BIG" }] } });
assert.equal(kv.get("welcome:photo"), "BIG");
await tgReq(msg(500, "/start", "newguy"));
const w = last(500);
assert.equal(w.method, "sendPhoto");
assert.equal(w.body.photo, "BIG");
assert.equal(w.body.reply_markup.inline_keyboard[1][0].url, "https://t.me/Buenos_Dias007");
// 13. переплата 300 грн → доступ
await tgReq(cb(600, "buy"));
await monoReq({ id: "t6", amount: 30000, comment: `Код: ${kv.get("user:600")}!` });
await flush();
assert.ok(kv.get("paid:600"));
console.log("И ещё 2 проверки (обложка, переплата) ✅");
