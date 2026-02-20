# nginx RTMP стример (Docker)

Приложение стримит видеофайлы в nginx RTMP: по конфигу задаёте список путей к видео — запускается нужное количество ffmpeg-стримов в цикле (`-stream_loop -1`).

## Структура

- **config.yaml** — пути к видео и параметры RTMP/ffmpeg
- **streamer.py** — читает конфиг, для каждого файла запускает ffmpeg и пушит в `rtmp://.../live/<key>`
- **nginx.conf** — конфиг nginx с RTMP (приложение `live`)
- **Docker** — сервисы `nginx` (RTMP-сервер) и `streamer` (ffmpeg по конфигу)

## Запуск в Docker

1. Положите видео в каталог `videos/` (или смонтируйте свой путь в `docker-compose.yml`).
2. В **config.yaml** в секции `streams` укажите пути к файлам **внутри контейнера**. В примере смонтирован `./videos` как `/home/video`, поэтому пути вида `/home/video/...`.
3. Запуск:

```bash
docker compose up -d
```

Просмотр логов стримера:

```bash
docker compose logs -f streamer
```

Просмотр RTMP:

- VLC: Медиа → Открыть URL → `rtmp://localhost:1935/live/<key>`
- ffplay: `ffplay rtmp://localhost:1935/live/<key>`

Просмотр HLS (удобно в браузере и мобильных):

- URL плейлиста: `http://localhost:8080/hls/<key>.m3u8`
- VLC: Медиа → Открыть URL → `http://localhost:8080/hls/<key>.m3u8`
- В браузере: через плеер с поддержкой HLS (например, hls.js) или просто открыть ссылку в Safari (нативно поддерживает HLS)

`<key>` — поле `key` из каждого элемента в `streams` в config.yaml (или имя файла без расширения, если `key` не задан).

## Конфиг config.yaml

```yaml
rtmp:
  host: nginx      # в Docker — имя сервиса; локально — localhost
  port: 1935
  app: live

streams:
  - video: /home/video/scenario_1/ролик1.mp4
    key: stream1
  - video: /home/video/ролик2.mp4
    key: stream2
# ключ key можно не указывать — возьмётся из имени файла
```

Количество стримов = количество записей в `streams`. Для каждого запускается отдельный процесс ffmpeg.

Параметры ffmpeg (опционально):

```yaml
ffmpeg:
  video_bitrate: 2000k
  maxrate: 2000k
  bufsize: 4000k
  preset: veryfast
  audio_bitrate: 128k
```

## Запуск без Docker (локально)

1. Установите nginx с модулем RTMP и ffmpeg.
2. Запустите nginx с этим `nginx.conf` (порт 1935).
3. В config.yaml укажите `rtmp.host: localhost`, пути к видео — локальные.
4. Установите зависимости и запустите стример:

```bash
pip install -r requirements.txt
python streamer.py
```

Переменная окружения `STREAMER_CONFIG` задаёт путь к конфигу (по умолчанию `config.yaml`).

## Порты

- **1935** — RTMP (публикация и воспроизведение).
- **8080** — HTTP: раздача HLS по пути `/hls/<key>.m3u8`, проверка живости по `/`.
