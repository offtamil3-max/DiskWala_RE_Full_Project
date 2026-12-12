FROM python:3.12-slim

# ffmpeg is required by yt-dlp for merging video+audio and for audio extraction.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1

# Render Web Service health endpoint (runtime PORT is supplied by Render).
EXPOSE 10000

CMD ["python", "main.py"]
