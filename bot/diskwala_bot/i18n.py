"""Minimal English/Tamil message catalog for the bot."""

LANGUAGES = ("en", "ta")

# key -> {lang: message}
MESSAGES = {
    "start": {
        "en": "Welcome to the DiskWala / video downloader bot.\nSend me a link and I will fetch it.",
        "ta": "DiskWala / video downloader bot ku welcome. Link e send chey, main fetch panne.",
    },
    "help": {
        "en": "Supported:\n• /start, /help, /set, /cancel, /stats\n• Any message containing a link (e.g. a shared DiskWala link or a video URL).\n• Commands: /set format <video|audio>, /set max <MB>",
        "ta": "Supported:\n• /start, /help, /set, /cancel, /stats\n• Link e contain kon message me send (எ.க. DiskWala link)\n• Commands: /set format <video|audio>, /set max <MB>",
    },
    "unsupported_link": {
        "en": "Unsupported link: {text}",
        "ta": "Unsupported link: {text}",
    },
    "no_links": {
        "en": "No link found in the message.",
        "ta": "Message me link e kaai illa.",
    },
    "unauthorized_user": {
        "en": "You are not allowed to use this bot.",
        "ta": "You are not allowed to use this bot.",
    },
    "invalid_args": {
        "en": "Invalid arguments. See /help.",
        "ta": "Invalid arguments. /help me check pannu.",
    },
    "invalid_format": {
        "en": "Invalid format. Use video or audio.",
        "ta": "Invalid format. video or audio use pannu.",
    },
    "invalid_max": {
        "en": "Invalid max size. Use a number of megabytes.",
        "ta": "Invalid max size. megabyte e number use pannu.",
    },
    "link_resolved": {
        "en": "Link resolved: {desc}",
        "ta": "Link resolved: {desc}",
    },
    "file_resolved": {
        "en": "File: {name} ({type}, {size})",
        "ta": "File: {name} ({type}, {size})",
    },
    "file_info_unavailable": {
        "en": "File details could not be fetched.",
        "ta": "File details fetch pannu naal tharai.",
    },
    "diskwala_file_app_gated": {
        "en": "The file was found, but the public API does not expose a download URL. The official DiskWala app is required to download this file.",
        "ta": "File found, amma public API download URL e tharumillum. This file download irunna official DiskWala app required.",
    },
    "diskwala_link_resolved": {
        "en": "DiskWala link resolved ({route}).",
        "ta": "DiskWala link resolved ({route}).",
    },
    "diskwala_resolver_error": {
        "en": "Could not resolve the DiskWala link: {error}",
        "ta": "DiskWala link resolve pannu naal tharai: {error}",
    },
    "download_started": {
        "en": "Downloading ({title})…",
        "ta": "Downloading ({title})…",
    },
    "download_progress": {
        "en": "Downloading {pct}% ({size})",
        "ta": "Downloading {pct}% ({size})",
    },
    "download_complete": {
        "en": "Download complete: {file} ({size})",
        "ta": "Download complete: {file} ({size})",
    },
    "download_cancelled": {
        "en": "Download cancelled.",
        "ta": "Download cancelled.",
    },
    "download_failed": {
        "en": "Download failed: {error}",
        "ta": "Download failed: {error}",
    },
    "download_rejected": {
        "en": "Download rejected: file exceeds the max size ({max_mb} MB).",
        "ta": "Download rejected: file exceeds max size ({max_mb} MB).",
    },
    "unknown_url": {
        "en": "This does not look like a video link.",
        "ta": "This does not look like a video link.",
    },
    "lang_set": {
        "en": "Language set to {lang}.",
        "ta": "Language set to {lang}.",
    },
    "set_format": {
        "en": "Download format set to {fmt}.",
        "ta": "Download format set to {fmt}.",
    },
    "set_max": {
        "en": "Max size set to {mb} MB.",
        "ta": "Max size set to {mb} MB.",
    },
    "settings": {
        "en": "Current settings: format={fmt}, max={mb} MB, concurrency={cc}/{cpu}.",
        "ta": "Current settings: format={fmt}, max={mb} MB, concurrency={cc}/{cpu}.",
    },
    "cancel_none": {
        "en": "No active download for you.",
        "ta": "You have no active download.",
    },
    "stats_total": {
        "en": "Total downloads: {total}",
        "ta": "Total downloads: {total}",
    },
    "stats_by_kind": {
        "en": "By type: {by_kind}",
        "ta": "By type: {by_kind}",
    },
    "usage": {
        "en": "Usage: /set format <video|audio> | /set max <MB> | /link <link> | /download <link>",
        "ta": "Usage: /set format <video|audio> | /set max <MB> | /link <link> | /download <link>",
    },
}


def translate(lang, key, **kwargs):
    """Translate a message, filling {placeholders}."""
    table = MESSAGES.get(key)
    if table is None:
        return key
    template = table.get(lang, table.get("en", key))
    for name, value in kwargs.items():
        template = template.replace("{" + name + "}", str(value))
    return template


class Translator:
    """Translation helper bound to the current language."""

    def __init__(self, lang):
        self.lang = lang if lang in LANGUAGES else "en"

    def __call__(self, key, **kwargs):
        return translate(self.lang, key, **kwargs)
