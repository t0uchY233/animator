# animator

Дайте агенту статью, PDF или ссылку на сайт. Он напишет сценарий, закажет рисунки у генератора изображений и озвучит реплики через Fish Audio. Локальный движок прорисует объекты по ходу рассказа и соберёт MP4.

[Посмотреть минутный ролик со звуком](https://github.com/t0uchY233/animator/releases/latest/download/master.mp4) · [С субтитрами](https://github.com/t0uchY233/animator/releases/latest/download/subtitles.mp4) · [Вертикальная версия](https://github.com/t0uchY233/animator/releases/latest/download/reels.mp4) · [Скачать animator.skill](https://github.com/t0uchY233/animator/releases/latest/download/animator.skill) · [English](README.md)

[![Первый кадр учебного примера. На линии три станка. Какой из них ограничивает выпуск?](skills/animator/assets/bottleneck/scene_00.png)](https://github.com/t0uchY233/animator/releases/latest/download/master.mp4)

Внутри скилла две сцены из русского урока о выборе процесса для автоматизации. Восемь реплик, оригинальная запись Fish Audio, рисунки и разметка. [Открыть исходники примера](skills/animator/assets/bottleneck/).

## Установить один скилл

```sh
npx skills add t0uchY233/animator --skill animator
```

Выберите агента в меню или добавьте `-a codex` либо `-a claude-code`. Перезапустите агента, если он читает навыки при старте. Можно обойтись без Node.js: распакуйте ZIP-архив `animator.skill` в каталог навыков, чтобы получился `animator/SKILL.md` рядом с `scripts/`, `references/` и `assets/`.

Для сборки нужны терминал, [uv](https://docs.astral.sh/uv/getting-started/installation/) и [FFmpeg](https://ffmpeg.org/download.html) с `ffprobe`, H.264 и AAC. Для субтитров нужны libass и шрифт с кириллицей, например DejaVu Sans. При первом запуске uv загрузит Python-зависимости и движок с моделью CRAFT (около 83 МБ). Рендер идёт на CPU.

## Проверить без ключей

> Используй animator. Собери встроенное демо про узкое место с оригинальным звуком в outputs/first. Покажи MP4.

Или из проекта с установленным скиллом:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

Откройте `outputs/first/master.mp4`. Если агент установил навык глобально, укажите фактический путь к `scripts/run.py`.

## Сделать свой выпуск

> Используй animator. Объясни статью новичку за минуту на одном сквозном примере. Нарисуй сцены генератором изображений в стиле встроенного урока. Озвучь через Fish Audio, дай послушать. Собери чистый мастер, версию с субтитрами и Reels.

- **Кадры.** Агенту нужен доступ к источнику и инструменту генерации изображений, например Nano Banana или встроенному генератору агента. `prompts` готовит задания, сам вызов делает агент. Он проверяет первую сцену, затем остальные. `regions` размечает заголовок, рисунки, подписи и стрелки на стандартной доске 2×2. Можно дать свои PNG.
- **Голос.** Задайте `FISH_AUDIO_API_KEY` и `FISH_AUDIO_VOICE` в окружении агента. [Параметры голоса из демо](skills/animator/references/runtime.md#commands). Можно дать готовые WAV с расшифровкой и временем реплик. Генераторы получают данные и могут брать плату. Если доступа нет, агент сохранит сценарий и задания, не подменяя результат примитивной графикой или машинным черновиком.
- **Проверка.** Независимый слушатель или вы сверяете речь с текстом. Если голос ошибся в ударении, достаточно заново записать одну реплику. Подтверждение привязано к записям, тексту и времени.
- **Монтаж.** Чистый мастер и версия с титрами выходят в 1280×720. Reels размещает всю доску в 1080×1920, без автоматического выбора фрагментов. Для обеих версий с титрами есть SRT. Границы реплик измерены по звуку, смена фраз внутри длинной реплики приблизительная. `resume` использует готовые неизменённые сцены.

[Команды](skills/animator/references/runtime.md) · [Как ставить задачи генератору](skills/animator/references/art.md) · [Формат проекта](skills/animator/references/scenes.md) · [MIT](LICENSE) · [Сторонние компоненты и права на медиа](THIRD_PARTY_NOTICES.md)
