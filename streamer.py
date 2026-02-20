#!/usr/bin/env python3
"""
Стример видео в nginx RTMP.
Читает config.yaml, для каждого видео запускает ffmpeg и стримит в rtmp://.../live/<key>.
"""

import os
import sys
import signal
import subprocess
from pathlib import Path


def load_config(path: str = "config.yaml") -> dict:
    try:
        import yaml
    except ImportError:
        print("Установите PyYAML: pip install pyyaml", file=sys.stderr)
        sys.exit(1)

    config_path = Path(path)
    if not config_path.exists():
        print(f"Конфиг не найден: {path}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def stream_key_from_path(video_path: str) -> str:
    """Имя стрима по умолчанию — имя файла без расширения."""
    return Path(video_path).stem


def build_ffmpeg_cmd(
    video_path: str,
    rtmp_url: str,
    *,
    video_bitrate: str = "2000k",
    maxrate: str = "2000k",
    bufsize: str = "4000k",
    preset: str = "veryfast",
    audio_bitrate: str = "128k",
) -> list[str]:
    return [
        "ffmpeg",
        "-stream_loop", "-1",
        "-re",
        "-i", video_path,
        "-c:v", "libx264",
        "-preset", preset,
        "-b:v", video_bitrate,
        "-maxrate", maxrate,
        "-bufsize", bufsize,
        "-c:a", "aac",
        "-b:a", audio_bitrate,
        "-f", "flv",
        rtmp_url,
    ]


def main():
    config = load_config(os.environ.get("STREAMER_CONFIG", "config.yaml"))
    rtmp_cfg = config.get("rtmp", {})
    host = rtmp_cfg.get("host", "localhost")
    port = rtmp_cfg.get("port", 1936)
    app = rtmp_cfg.get("app", "live")

    ffmpeg_cfg = config.get("ffmpeg", {})
    video_bitrate = ffmpeg_cfg.get("video_bitrate", "2000k")
    maxrate = ffmpeg_cfg.get("maxrate", "2000k")
    bufsize = ffmpeg_cfg.get("bufsize", "4000k")
    preset = ffmpeg_cfg.get("preset", "veryfast")
    audio_bitrate = ffmpeg_cfg.get("audio_bitrate", "128k")

    streams_cfg = config.get("streams", [])
    if not streams_cfg:
        print("В config.yaml не указано ни одного стрима в streams.", file=sys.stderr)
        sys.exit(1)

    processes = []
    base_url = f"rtmp://{host}:{port}/{app}"

    for item in streams_cfg:
        if isinstance(item, str):
            video_path = item
            key = stream_key_from_path(video_path)
        else:
            video_path = item["video"]
            key = item.get("key") or stream_key_from_path(video_path)

        if not os.path.isfile(video_path):
            print(f"Файл не найден, пропуск: {video_path}", file=sys.stderr)
            continue

        rtmp_url = f"{base_url}/{key}"
        cmd = build_ffmpeg_cmd(
            video_path,
            rtmp_url,
            video_bitrate=video_bitrate,
            maxrate=maxrate,
            bufsize=bufsize,
            preset=preset,
            audio_bitrate=audio_bitrate,
        )
        print(f"Запуск стрима: {video_path} -> {rtmp_url}")
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        processes.append((key, proc))

    if not processes:
        print("Нет валидных стримов для запуска.", file=sys.stderr)
        sys.exit(1)

    def shutdown(signum=None, frame=None):
        for key, proc in processes:
            proc.terminate()
            print(f"Остановка стрима: {key}")
        for _, proc in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    print(f"Стримят {len(processes)} поток(ов). Остановка: Ctrl+C или SIGTERM.")
    while True:
        import time
        time.sleep(60)
        for key, proc in processes:
            if proc.poll() is not None:
                stderr = (proc.stderr.read().decode(errors="replace") if proc.stderr else "")[:500]
                print(f"Стрим {key} завершился (код {proc.returncode}). stderr: {stderr}", file=sys.stderr)


if __name__ == "__main__":
    main()
