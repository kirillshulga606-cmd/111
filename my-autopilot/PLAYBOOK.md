# Автопилот MY (@my.all.about.ai)

Отдельно от «Молодого успеха»: не трогать его задачи, воркер, бота и ветку claude/project-thread-iy1xvu.

## Правила Босса (26.12)
- Эталон: examples/002-3d.spec.json (+ collage.py) и final-v2 в /mnt/project-files/my/carousels/002-3d/.
- Тройной хук на обложке: 3 картинки встык (РЕЗУЛЬТАТ, не скриншот сайта), крупный вопрос, обещание.
- На первом слайде сразу ясно, для чего это человеку с нейросетью (сайт, видео кодом, игра).
- Сайты берём только реально крутые. Названий в слайдах и подписи не говорить: всё в Telegram.
- Говорить «лежит в Telegram» только о том, что там есть: поле tg_links, проверка engine/tg_check.py. Нет ссылки в канале = карусель не выходит.
- Простой язык, как у школьника. Без длинных тире, без выдуманных цифр и фактов. Финал ведёт в Telegram.
- Картинки только свои рендеры или со свободной лицензией (CC0: polyhaven, ambientcg, quaternius и т. п.), ИИ-подделки под чужой результат не делать. Не повторяются (log/used.json). Источник каждой в photos/SOURCES.txt.

## Один слот
1. `git pull` на ветке claude/project-thread-qg1xey. Прочитать log/topics.md (темы и сайты не повторять).
2. Посмотреть канал https://t.me/s/molodoy_uspeh_AI: какие ссылки там есть и ещё не использованы.
3. Босс постит в Telegram сам (26.12), бот туда не пишет. Если свободных ссылок нет: проверить новые крутые сайты, написать Боссу в тред список для поста и пропустить слот, пока их нет в канале.
4. runs/ДАТА/ЧЧММ-slug/: photos/, spec.json (id, issue, title, caption с 4-6 хэштегами, tg_links, slides, final).
5. `python3 engine/render.py spec.json out` → ok; посмотреть out/contact.jpg глазами.
6. `AP_URL=<воркер> python3 engine/upload.py spec.json out "ДАТА ЧЧ:ММ"`.
7. В момент слота `POST /api/run-now`, затем `POST /api/post-now?id=` до published (заголовок X-AP-Key из /mnt/project-files/my/autopilot/api-key.txt).
8. Дописать log/topics.md, commit, push.

## Ещё не подключено
Воркер не развёрнут, TikTok MY не подключён к Zernio, расписание не создано, анализ (нужен MY в Windsor) после первых постов.
