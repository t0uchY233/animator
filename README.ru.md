<div align="center">

# animator

**Превращает статью, сайт или PDF в рисованный обучающий whiteboard-ролик с озвучкой, синхронными субтитрами и динамичным вертикальным Reels 9:16.**

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-Codex_%7C_Claude_Code_%7C_Antigravity-111827?style=flat-square)](skills/animator/SKILL.md)
[![Render](https://img.shields.io/badge/Рендер-Локальный_CPU_%2B_FFmpeg-2563EB?style=flat-square)](skills/animator/references/runtime.md)
[![Outputs](https://img.shields.io/badge/Форматы-16%3A9_%7C_Титры_%7C_9%3A16_Reels-16A34A?style=flat-square)](#как-выглядит-результат)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square)](LICENSE)

[Быстрый старт](#установить-один-скилл) · [Архитектура](#архитектура) · [Свой ролик](#сделать-свой-выпуск) · [Команды](skills/animator/references/runtime.md) · [**English 🇬🇧**](README.md)

<br/>

<img src="examples/demo-landscape.gif" alt="Обучающий whiteboard-ролик по Schema-Guided Reasoning — живая прорисовка маркером, субтитры и плавный pan-переход между досками" width="840" />

<sub><i>Фрагмент реального ролика по статье про Schema-Guided Reasoning: пошаговая прорисовка элементов по ходу речи, синхронные субтитры, смена композиций (<code>split</code> → <code>stack</code>) и плавный горизонтальный pan-переход между досками (0,45 с).</i></sub>

</div>

---

## Как выглядит результат

Каждая доска подбирает композицию под смысл блока вместо однообразной сетки 2×2 — а в экспорте доступны и горизонтальный формат 16:9, и вертикальный Reels 9:16 с динамической виртуальной камерой.

<table>
  <tr>
    <th width="64%">Свободные композиции и кластерная разметка (16:9)</th>
    <th width="36%">Динамическая pan-and-zoom камера (9:16 Reels)</th>
  </tr>
  <tr>
    <td align="center">
      <img src="examples/demo-freeform.gif" alt="Свободная композиция доски с прорисовкой по кластерам чернил" width="100%" />
      <br/>
      <sub>Нестандартные схемы размечаются автоматически через карту кластеров (<code>scene_XX.clusters.png</code>) — ни один штрих не теряется.</sub>
    </td>
    <td align="center">
      <img src="examples/demo-reels.gif" alt="Вертикальная версия 1080x1920 Reels с динамическим наездом камеры на активный блок" width="260" />
      <br/>
      <sub>Виртуальная камера плавно ведёт зрителя по активным блокам и отъезжает к общей схеме в финале сцены.</sub>
    </td>
  </tr>
</table>

---

## Ключевые возможности

- **Живые разнообразные композиции** — `split`, `pipeline`, `schema`, `hub`, `staircase`, `grid` и свободные авторские схемы (2–5 смысловых блоков на доску).
- **Умная разметка областей и кластеров** — `regions` сам находит колонки, полосы и сетки, а для свободных иллюстраций строит пронумерованную карту кластеров чернил (`scene_XX.clusters.png`).
- **Настоящая прорисовка на CPU** — локальный движок с моделью CRAFT прорисовывает реальные штрихи и подписи без GPU.
- **Плавные переходы и умный Reels** — между досками автоматически вставляется горизонтальный pan-переход 0,45 с (с точным сдвигом SRT), а `--reels` собирает 1080×1920 с плавным наездом и отъездом камеры.
- **Контроль речи без перезаписи всего ролика** — озвучка через Fish Audio (или свои WAV), пересборка отдельной реплики через `--redo` и криптографическое подтверждение (`approval.sha256`).
- **Кэширование неизменённых сцен (`resume`)** — повторный рендер переиспользует готовые сегменты по хэшу.

---

## Архитектура

Агент отвечает за педагогику, сценарий, вызов генератора изображений и проверку качества. Локальный рантайм скилла берёт на себя промпты, разметку областей, кэш озвучки и детерминированный рендер видео на CPU.

```mermaid
flowchart LR
    SRC["📄 Источник<br/>Статья · Сайт · PDF"] --> PLAN["✍️ Сценарий и редактура<br/>pedagogy_plan.md<br/>storyboard.json"]

    PLAN --> PROMPTS["🎨 prompts<br/>Брифы под каждую доску<br/>(split · stack · freeform)"]
    PROMPTS --> IMGGEN["🖼️ Генератор картинок<br/>Nano Banana / встроенный<br/>→ scene_XX.png"]
    IMGGEN --> REGIONS["🔍 regions / clusters<br/>Авторазметка или карта<br/>кластеров чернил"]

    PLAN --> AUDIO["🎙️ audio<br/>Fish Audio / свои WAV<br/>(кэш .speech + --redo)"]
    AUDIO --> QC["👂 validate и approve<br/>Прослушивание речи<br/>→ approval.sha256"]

    REGIONS --> RENDER["🎬 Локальный CPU-рендер<br/>Прорисовка CRAFT<br/>Pan-переходы 0,45 с<br/>FFmpeg + libass"]
    QC --> RENDER

    RENDER --> OUT1["📺 master.mp4<br/>1280×720 чистый"]
    RENDER --> OUT2["💬 subtitles.mp4 + .srt<br/>1280×720 с титрами"]
    RENDER --> OUT3["📱 reels.mp4 + .srt<br/>1080×1920 pan & zoom"]
```

| Этап | Команда / артефакт | Что делает |
|---|---|---|
| **1. Сценарий** | `storyboard.json` | Разбирает материал на сквозной пример и 2–5 блоков на доску с разными композициями. |
| **2. Иллюстрации** | `prompts` → `scene_XX.png` → `regions` | Готовит задания под стиль доски, генерирует PNG через инструмент агента, привязывает блоки к репликам. |
| **3. Озвучка** | `audio` → `validate` → `approve` | Записывает или подключает WAV, проверяет ударения на слух, фиксирует хэш `approval.sha256`. |
| **4. Сборка MP4** | `render` / `resume` | Прорисовывает штрихи в такт голосу, добавляет pan-переходы и собирает 16:9 + динамичный Reels 9:16. |

---

## Установить один скилл

```sh
npx skills add t0uchY233/animator --skill animator
```

Выберите агента в меню или добавьте `-a codex` / `-a claude-code` (перезапустите агента, если он кэширует скиллы при старте). Без Node.js можно скачать `animator.skill` из [GitHub Releases](https://github.com/t0uchY233/animator/releases/latest) и распаковать в каталог навыков, чтобы `animator/SKILL.md` лежал рядом с `scripts/`, `references/` и `assets/`.

**Локальные требования:** терминал, [uv](https://docs.astral.sh/uv/getting-started/installation/) и [FFmpeg](https://ffmpeg.org/download.html) (`ffprobe`, `libx264`, `AAC`, а для титров — `libass` и шрифт с кириллицей, например DejaVu Sans). При первом запуске `uv` создаст изолированное окружение и скачает модель CRAFT (~83 МБ). GPU не требуется.

---

## Проверить без API-ключей

Внутри скилла уже лежит готовый [русский урок на две доски про узкое место](skills/animator/assets/bottleneck/) — оригинальные AI-иллюстрации, восемь реплик, проверенная озвучка Fish Audio, тайминги и области прорисовки:

> Используй animator. Собери встроенное демо про узкое место с оригинальным звуком в `outputs/first`. Покажи MP4.

Или напрямую из терминала:

```sh
RUN="$PWD/.agents/skills/animator/scripts/run.py"
uv run --no-project --script "$RUN" doctor
uv run --no-project --script "$RUN" demo outputs/first
```

Откройте `outputs/first/master.mp4` (можно добавить `--subtitles` или `--reels`). Если навык установлен глобально, укажите фактический путь к `scripts/run.py`.

---

## Сделать свой выпуск

> Используй animator. Объясни статью новичку за минуту на одном сквозном примере. Нарисуй сцены генератором изображений в стиле встроенного урока. Озвучь через Fish Audio, дай послушать. Собери чистый мастер, версию с субтитрами и Reels.

- **Кадры.** Дайте агенту доступ к источнику и генератору изображений (Nano Banana или встроенному инструменту). `prompts` готовит бриф под каждую сцену (`split`, `pipeline`, `schema`, `hub`, `staircase`, `grid` и свободные схемы). Агент проверяет первую пилотную доску, затем остальные, и запускает `regions` (авторазметка или кластерная карта `scene_XX.clusters.png`). Можно передать готовые PNG.
- **Голос.** Задайте `FISH_AUDIO_API_KEY` и `FISH_AUDIO_VOICE` в окружении агента ([параметры из демо](skills/animator/references/runtime.md#commands)) или передайте готовые WAV с расшифровкой и таймингами. Без доступа агент сохранит сценарий и задания, не подменяя результат примитивными иконками или робо-озвучкой.
- **Проверка.** Независимый слушатель или вы сверяете WAV с `narration_final.txt`. Ошибку в одном слове можно переписать точечно через `--redo <scene> <beat>`.
- **Монтаж.** Чистый мастер и версия с субтитрами выходят в 1280×720 (`master.mp4`, `subtitles.mp4` + `.srt`), а вертикальная версия 1080×1920 (`reels.mp4` + `.srt`) ведёт динамическую pan-and-zoom камеру по каждому активному блоку. Команда `resume` переиспользует готовые неизменённые сегменты.

---

<div align="center">

[Команды и запуск](skills/animator/references/runtime.md) · [Арт-дирекшн](skills/animator/references/art.md) · [Редактура](skills/animator/references/editorial.md) · [Формат проекта](skills/animator/references/scenes.md) · [Релизы](https://github.com/t0uchY233/animator/releases/latest) · [Лицензия MIT](LICENSE) · [Сторонние компоненты](THIRD_PARTY_NOTICES.md)

</div>
