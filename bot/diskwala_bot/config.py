"""Runtime configuration loaded from environment variables / .env file."""

import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name, default):
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _float_env(name, default):
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


class Config:
    """All tunables for the downloader bot."""

    BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
    BOT_USERNAME = os.environ.get("BOT_USERNAME", "")

    # DiskWala public (unauthenticated) API used to resolve links.
    DISKWALA_API_BASE = os.environ.get("DISKWALA_API_BASE", "https://udapi.diskwala.com/api/v1/")
    API_TIMEOUT = _float_env("DISKWALA_API_TIMEOUT", 20.0)

    ALLOWED_USER_IDS = {
        part
        for part in os.environ.get("ALLOWED_USER_IDS", "").replace(",", " ").split()
        if part
    }

    MAX_CONCURRENT = max(1, _int_env("MAX_CONCURRENT", 1))
    MAX_CONCURRENT_PER_USER = max(1, _int_env("MAX_CONCURRENT_PER_USER", 1))

    # Standard hosted Telegram Bot API upload ceiling is about 50 MB.
    # Keep a small margin for a reliable upload on the hosted API.
    TELEGRAM_UPLOAD_LIMIT_MB = max(1, _int_env("TELEGRAM_UPLOAD_LIMIT_MB", 49))
    MAX_FILE_SIZE_MB = min(
        TELEGRAM_UPLOAD_LIMIT_MB,
        max(1, _int_env("MAX_FILE_SIZE_MB", 45)),
    )
    MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

    TELEGRAM_API_SERVER_URL = os.environ.get("TELEGRAM_API_SERVER_URL", "")

    COOKIES_FILE = os.environ.get("COOKIES_FILE", "")

    # yt-dlp behaviour
    YTDLP_FORMAT = os.environ.get("YTDLP_FORMAT", "bestvideo*+bestaudio/best")
    YTDLP_AUDIO_FORMAT = os.environ.get("YTDLP_AUDIO_FORMAT", "ba")


CONFIG = Config()
