# DiskWala / video downloader Telegram bot

A Telegram bot that accepts the links the DiskWala app supports and downloads
videos/files. It supports:

* **DiskWala share links** (the routes the APK declares as verified App Links)
* **Short links** (`dskw.us/<code>`, `diskwala.com/c/<code>`)
* **Direct HTTP(S) file URLs** via a streamed HTTP downloader
* **Supported video/audio pages** via `yt-dlp`

## Supported link forms

| Link | Meaning |
| --- | --- |
| `https://www.diskwala.com/app/<24-hex-id>` | DiskWala file link |
| `https://www.diskwala.com/creator/<24-hex-id>` | DiskWala creator link |
| `https://www.diskwala.com/playlist/<24-hex-id>` | DiskWala playlist link |
| `http(s)://(www.)diskwala.com/(app\|creator\|playlist)/<24-hex>` | Same as above (case-insensitive host handling) |
| `diskwala://app\|creator\|playlist/<24-hex>` | Custom scheme form of the same routes |
| `https://dskw.us/<code>` or `https://www.diskwala.com/c/<code>` | Short link (resolves to a creator) |

IDs are 24 hexadecimal characters. Anything else is treated as a generic URL
and handed to the video downloader.

## How a link is processed

1. The message (or `/link` / `/download <text>`) is scanned for URLs.
2. DiskWala links are resolved through the public DiskWala API
   (`udapi.diskwala.com/api/v1/`):
   * short codes via `GET /public/c/{code}`
   * files via `POST /file/temp_info` with `{"id": "<24-hex>"}`
   * creators via `POST /file/creator_info`
   * playlists via `POST /file/playlist_info`
3. For file links, if the API response exposes a media URL, the file is
   downloaded directly. Otherwise the bot reports the file metadata and
   that the file is app-gated (the official DiskWala app is required —
   the CDN requires a per-link signature issued by the service).
4. Generic URLs with a known file extension are streamed directly; supported
   video/audio pages are handled by `yt-dlp` (video+audio merge to mp4, or
   audio-only to mp3). Downloads enforce a size limit, clean up partial files,
   and report progress where the source provides it.

## Commands

| Command | Action |
| --- | --- |
| `/start` | Welcome |
| `/help` | Show help |
| `/set format <video\|audio>` | Choose yt-dlp format (`video` = merge to mp4, `audio` = mp3) |
| `/set max <MB>` | Change the max download size |
| `/settings` | Show current settings |
| `/lang en\|ta` | Switch message language |
| `/link <text>` or `/download <text>` | Process the given text |
| `/cancel` | Cancel the active download of the current user |
| `/stats` | Show download statistics |

Any message containing a link is treated as a download request automatically.

## Setup

```bash
git clone <repo>
cd bot
cp .env.example .env
# edit .env and set BOT_TOKEN
pip install -r requirements.txt
python main.py
```

Dependencies: `python-telegram-bot`, `httpx`, `yt-dlp`, `python-dotenv`.
`ffmpeg` is required for merging video+audio and for audio extraction.

## Configuration (environment variables)

| Variable | Default | Description |
| --- | --- | --- |
| `BOT_TOKEN` | *(required)* | Telegram bot token |
| `BOT_USERNAME` | | Bot username (optional) |
| `DISKWALA_API_BASE` | `https://udapi.diskwala.com/api/v1/` | DiskWala public API base |
| `ALLOWED_USER_IDS` | *(empty = all)* | Comma/space separated Telegram user IDs |
| `MAX_CONCURRENT` | `1` | Global download concurrency |
| `MAX_CONCURRENT_PER_USER` | `1` | Per-user download concurrency |
| `MAX_FILE_SIZE_MB` | `45` | Maximum download size in MB (defaults to hosted Telegram upload limit) |\n| `TELEGRAM_UPLOAD_LIMIT_MB` | `49` | Maximum upload size for the standard hosted Telegram Bot API |
| `COOKIES_FILE` | | Cookie jar for extracting private media |
| `YTDLP_FORMAT` | `bestvideo*+bestaudio/best` | yt-dlp format string |
| `YTDLP_AUDIO_FORMAT` | `ba` | yt-dlp audio-only format |

`TELEGRAM_API_SERVER_URL` may be set when running behind a local Bot API
server (needed for uploads larger than 50 MB with the official Bot API).

## Deploy on Render (free Web Service)

This project can run as a **Render Web Service** (not a Background Worker).
Telegram updates are received through long polling, while a lightweight
built-in HTTP health server listens on the port supplied by Render.

Create a Web Service connected to this repository and use:

| Setting | Value |
| --- | --- |
| Runtime | Docker |
| Branch | main |
| Root Directory | `bot` |
| Dockerfile Path | `./Dockerfile` |
| Docker Build Context Directory | `.` |
| Docker Command | Leave empty |
| Health Check Path | `/health` |

Add this environment variable:

- `BOT_TOKEN`: your Telegram BotFather token.

Render supplies `PORT` automatically. Do not hard-code it in the dashboard.
The app binds the health server to `0.0.0.0:$PORT`, so Render detects an open
port while the Telegram bot continues polling in the same Web Service. The
standard hosted Telegram Bot API has a roughly 50 MB upload ceiling, so the
project defaults to a 45 MB download cap. Larger files need a separately
configured local Telegram Bot API server and suitable storage; a Render free
Web Service alone does not remove that Telegram limit.

Do not run a second copy of this bot with the same token at the same time;
multiple polling instances can conflict.

## Docker

```bash
cp .env.example .env
docker build -t diskwala-bot .
docker run -e BOT_TOKEN=... -v $(pwd):/app diskwala-bot
```

Or with docker compose (requires a `.env` file in `bot/`).

A systemd unit is provided at `bot/systemd/diskwala_bot.service`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Project layout

```
bot/
├── main.py                 # entry point, registers the message handler
├── conftest.py
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── systemd/
│   └── diskwala_bot.service
├── diskwala_bot/
│   ├── __init__.py
│   ├── config.py           # environment based configuration
│   ├── i18n.py             # English / Tamil message catalog
│   ├── links.py            # parsing of the supported link forms
│   ├── diskwala_api.py     # public DiskWala API client
│   ├── downloader.py       # direct download + yt-dlp integration
│   ├── handlers.py         # Telegram handlers, concurrency, jobs
│   └── storage.py          # SQLite download statistics
└── tests/
    ├── test_links.py
    ├── test_diskwala_api.py
    └── test_downloader.py
```

## Limitations

* DiskWala file content is served through signed CDN links
  (`x-dw-sig` required). The bot does not forge those signatures; when the
  public API does not expose a download URL, the file is reported as
  app-gated.
* The public DiskWala API masks file/creator names (server-side censoring),
  so only metadata is shown for DiskWala links.
* yt-dlp support depends on `ffmpeg` and on the target site allowing
  extraction.
