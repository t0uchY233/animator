# animator

Один навык для рисованных обучающих видео. Дайте агенту ссылку, статью, PDF или готовые рисунки. На выходе получите MP4 с озвучкой, субтитрами и отдельную вертикальную версию для Reels.

[English](README.md) · [Скачать animator.skill](https://github.com/t0uchY233/animator/releases/latest/download/animator.skill)

![Как работает дождевой сад](examples/rain.gif)

## Установка

```sh
npx skills add t0uchY233/animator --skill animator
```

Выберите агента в меню. Для конкретного агента добавьте `-a codex` или `-a claude-code`. Если навыки загружаются при старте, перезапустите агента. Без Node.js можно распаковать ZIP-архив `animator.skill` в каталог навыков агента. Внутри папки `animator/` должны лежать `SKILL.md`, `scripts/`, `references/` и `assets/`.

Агенту нужен терминал, [uv](https://docs.astral.sh/uv/getting-started/installation/) и [FFmpeg](https://ffmpeg.org/download.html) с `ffprobe` и `libx264`. В Ubuntu и Debian для рендера, русской локальной озвучки и субтитров подойдут `ffmpeg`, `espeak-ng` и `fonts-dejavu-core`. При первом запуске uv загрузит Python-зависимости и движок с моделью CRAFT размером около 83 МБ. Для локальной работы не нужны видеокарта и ключи API.

## Первый запуск

Скажите агенту:

> Используй animator. Покажи встроенный пример про дождевой сад без звука. Сохрани ролик в outputs/first. Не используй внешние сервисы.

Или запустите помощник вручную из проекта, где установлен навык:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

В другой среде укажите реальный путь к `scripts/run.py`. Результат появится в `outputs/first/master.mp4`.

## Свой ролик

> Сделай по статье минутный ролик для новичков. Покажи один пример от начала до конца. Реплики озвучь по-русски через eSpeak NG, дай мне их прослушать. Собери чистый мастер, версию с субтитрами и Reels. Приложи SRT.

Агенту нужен доступ к источнику. Для кадров подойдут его генератор изображений, собственные программные рисунки или ваши PNG. Озвучку можно записать самостоятельно, создать локально через Flite (английский) или eSpeak NG (`--provider espeak --voice ru`). Fish Audio отправляет текст во внешний сервис, требует ключ и доступный вам голос. Сам агент и его генератор рисунков тоже могут работать в облаке.

Перед сборкой каждую запись должен прослушать независимый проверяющий или пользователь. Команда `approve` фиксирует подтверждение для конкретной записи, реплик и временных меток. После изменения звука проверку нужно повторить. Для восстановления используйте `resume` с прежними флагами.

Мастер и горизонтальная версия с субтитрами имеют размер 1280×720. Вертикальная версия 1080×1920 сохраняет весь рисунок и не выбирает фрагменты автоматически. Для встроенных субтитров нужен FFmpeg с libass. Внутри длинной реплики время делится между фразами приблизительно, паузы между репликами остаются пустыми.

Примеры с английской локальной озвучкой: [дождевой сад по статье](https://github.com/t0uchY233/animator/releases/latest/download/rain.mp4), [запрос DNS](https://github.com/t0uchY233/animator/releases/latest/download/dns.mp4), [вертикальный ролик про рюкзак](https://github.com/t0uchY233/animator/releases/latest/download/pack.mp4). [Команды](skills/animator/references/runtime.md) · [Формат проекта](skills/animator/references/scenes.md) · [Исходники примеров](README.md#three-small-projects).

На [сервере GitHub Actions с Ubuntu](https://github.com/t0uchY233/animator/actions/runs/51017303778) рендер каждого примера длительностью 8–11 секунд занял около 4–5 секунд на одном логическом ядре. Сценарий, рисунки и проверенная озвучка к этому моменту уже были готовы.

[MIT](LICENSE). В основе [whiteboard-animator](https://github.com/masihsultani/whiteboard-animator) Масиха Султани. [Сведения о сторонних компонентах](THIRD_PARTY_NOTICES.md).
