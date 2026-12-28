# Автопилот TikTok @molodoy.uspeh

5 каруселей в день (01:00, 12:00, 15:30, 19:00, 22:00 по Кишинёву), по 5-9 слайдов в утверждённом стиле.
Работает без компьютера Босса и бесплатно.

```
07:40                 облачная задача Claude  → все карусели дня → воркер (очередь + JPG)
за 45 минут до слота  короткая проверка: карусель стоит? нет = собрать одну
в момент слота        POST /api/run-now       → воркер → Zernio → пост в TikTok (фото, описание, звук Босса)
04:00                 облачная задача Claude  → анализ цифр → отчёт в Telegram
```

| Файл | Что делает |
|---|---|
| `PLAYBOOK.md` | инструкция для ежевечерней задачи Claude: правила стиля, фото, тесты |
| `engine/gen6.py` | JSON-спека → 5-9 HTML-слайдов (последний = Telegram-финал под тему) |
| `engine/render.py` | рендер, автоподгонка под безопасную зону TikTok, JPG 1080×1920, контакт-лист |
| `engine/brain.py` | база каруселей, история цифр, сравнение с аккаунтом, правила и отчёт (`test_brain.py` = проверка) |
| `engine/day.py` | какие слоты дня уже стоят в очереди |
| `engine/upload.py` | отправить карусель в очередь воркера на слот |
| `worker/worker.js` | Cloudflare-воркер: хранение картинок, расписание, TikTok API, Telegram, статистика |
| `log/` | история тем, выводы тестов |

Проверка воркера локально: `node worker/test.mjs`.

## Настройка (один раз)

### 1. Приложение TikTok (Босс, developers.tiktok.com)
1. Войти аккаунтом @molodoy.uspeh → Manage apps → Connect an app (владелец: личный аккаунт).
2. App details: имя **Molodoy Uspeh Studio**, иконка = аватар канала, Website `https://molodoy-autopilot.vesch-ua.workers.dev/`,
   Terms `…/terms`, Privacy `…/privacy`, платформа Web.
3. Products: **Login Kit** (Redirect URI `https://molodoy-autopilot.vesch-ua.workers.dev/callback`), **Content Posting API** (Direct Post выключен), **Display API**.
   Scopes: `user.info.basic`, `video.upload`, `video.list`.
4. URL properties → URL prefix `https://molodoy-autopilot.vesch-ua.workers.dev/m/` → TikTok даёт файл подтверждения; Claude кладёт его через `/api/file`.
5. Сначала **Sandbox**: создать песочницу, добавить target user @molodoy.uspeh. Если черновики проходят в песочнице, проверка TikTok не нужна. Иначе Submit for review.
6. Client key и Client secret Босс сам вставляет в секреты воркера (шаг 2).

### 2. Cloudflare-воркер (аккаунт Босса, рядом с ботом курса)
1. Workers → Create → имя `molodoy-autopilot` → вставить `worker/worker.js`.
2. Settings → Bindings → KV namespace: переменная `DB` → `course_bot_db` (общий с ботом: оттуда берётся чат Босса).
3. Variables: `PUBLIC_ORIGIN` = `https://molodoy-autopilot.vesch-ua.workers.dev`.
   Secrets: `BOT_TOKEN` (тот же, что у бота курса), `TT_CLIENT_KEY`, `TT_CLIENT_SECRET`, `AP_SECRET` (любая длинная случайная строка).
4. Будильник (cron на аккаунте занят): Durable Object, привязка `TICK` → класс `Ticker` (SQLite), см. `worker/wrangler.toml`.
   Проверка: `GET /api/state` → `"alarm": true`. Без привязки воркер работает по-старому, слот дёргает задача Claude. **28.12: код готов и проверен локально, на Cloudflare ещё не загружен.**
5. Открыть `https://molodoy-autopilot.vesch-ua.workers.dev/auth?key=AP_SECRET` → войти в TikTok → «Готово ✅».

### 3. Облачное окружение Claude
- Разрешить хост `molodoy-autopilot.vesch-ua.workers.dev`.
- Секрет сети для этого хоста: заголовок `X-AP-Key` = AP_SECRET (Claude его не видит, прокси подставляет сам).
- Ежевечерняя задача (23:10 Кишинёв, новая сессия) с промтом «Выполни autopilot/PLAYBOOK.md».

## API воркера (ключ: заголовок X-AP-Key)
`PUT /api/img?id=&n=01` (JPEG) · `POST /api/queue` `{id, slot(UTC ISO), n:<число слайдов>, title, caption}` · `POST /api/cancel?slot=` ·
`GET /api/state` · `GET /api/stats` · `PUT /api/file?path=/m/…txt` · `POST /api/run-now` · `POST /api/post-now?id=` (опубликовать или обновить статус, `&tg=1` = при неудаче в бот) · `POST /api/mode?mode=auto|telegram` · `POST /api/test-tg`


## Подключение (20.12, упрощено)
Ключи TikTok Босс вставляет на https://molodoy-autopilot.vesch-ua.workers.dev/setup (хранятся в KV ap:cfg), кнопка сразу ведёт на вход в TikTok.
API воркера: заголовок X-AP-Key = api_key из autopilot/config.json (в воркере только его SHA-256). Секрет сети в настройках Claude не нужен.
Повторный вход в TikTok: POST /api/connect-link → разовая ссылка /connect?t=… (3 ч).

## Автопубликация (22.12)
Zernio (zernio.com, бесплатный тариф) подключён к @molodoy.uspeh. Ключ Босс вставляет на `/setup-post` воркера (KV `ap:zer`), в репозитории его нет.
Режим `auto`: успешный пост в Telegram не дублируется; при ошибке карусель уходит в бот. Вернуть ручную выкладку: `POST /api/mode?mode=telegram`.

## Звуки (23.12)
`log/sounds.json`: звуки Босса и учёт кругов. Номер звука = цифры в конце ссылки `tiktok.com/music/…-<id>`; он передаётся в `musicSoundInfo.musicSoundId`.
Документация Zernio обещает так только коммерческие треки, но на личном аккаунте обычные звуки принимаются (проверено 23.12 закрытым постом). Если перестанет работать, пост выйдет с музыкой TikTok.
Новые звуки: Босс делится ссылкой на звук в бот, `POST /api/sounds` забирает их (Telegram хранит сообщения 24 часа, слоты забирают чаще).
