FROM python:3.14-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/videos
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY streamer.py .

# Конфиг и видео монтируются при запуске
ENTRYPOINT ["python", "-u", "streamer.py"]
CMD []
