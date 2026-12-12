"""Telegram command and message handlers for the downloader bot."""

import asyncio
import os
import tempfile
import time
import threading
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from telegram import Update
from telegram.ext import ContextTypes

from . import i18n, links, diskwala_api, downloader
from .config import CONFIG
from .storage import StatsDB


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def format_size(num):
    if num is None:
        return "-"
    try:
        num = float(num)
    except (TypeError, ValueError):
        return "-"
    if num < 1024:
        return "{} B".format(int(num))
    units = ["KB", "MB", "GB", "TB"]
    value = num / 1024.0
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return "{:.1f} {}".format(value, unit)
        value /= 1024.0


def is_allowed(update):
    user = update.effective_user
    if user is None:
        return False
    if CONFIG.ALLOWED_USER_IDS and str(user.id) not in CONFIG.ALLOWED_USER_IDS:
        return False
    return True


def get_controller(context):
    return context.application.bot_data["controller"]


# ---------------------------------------------------------------------------
# controller
# ---------------------------------------------------------------------------

class Controller:
    """Owns settings, rate limits and download jobs."""

    def __init__(self, application):
        self.app = application
        self.bot = application.bot
        self.data = application.bot_data
        self.settings = {"lang": "en", "format": "video", "max_size_mb": CONFIG.MAX_FILE_SIZE_MB}
        self._sem_global = asyncio.Semaphore(CONFIG.MAX_CONCURRENT)
        self._sem_by_user = {}
        self._api = None
        self.jobs = {}

    # -- access / i18n ---------------------------------------------------
    def translate(self, key, **kwargs):
        return i18n.translate(self.settings["lang"], key, **kwargs)

    # -- rate limits -----------------------------------------------------
    def _sem_for(self, user_id):
        if user_id not in self._sem_by_user:
            self._sem_by_user[user_id] = asyncio.Semaphore(CONFIG.MAX_CONCURRENT_PER_USER)
        return self._sem_by_user[user_id]

    @asynccontextmanager
    async def limit(self, user_id):
        await self._sem_global.acquire()
        sem = self._sem_for(user_id)
        await sem.acquire()
        try:
            yield
        finally:
            sem.release()
            self._sem_global.release()

    # -- DiskWala API ----------------------------------------------------
    def get_api(self):
        if self._api is None:
            self._api = diskwala_api.make_api()
        return self._api

    async def resolve_link(self, parsed):
        loop = asyncio.get_event_loop()
        api = self.get_api()
        return await loop.run_in_executor(None, api.resolve_link, parsed)

    # -- settings --------------------------------------------------------
    def max_bytes(self):
        return self.settings["max_size_mb"] * 1024 * 1024

    def enqueue(self, update, url, kind, note_text):
        chat = update.effective_chat or update.effective_user
        chat_id = chat.id
        user = update.effective_user
        user_id = user.id if user else None

        existing = self.jobs.get(chat_id)
        if existing and not existing["task"].done():
            return False

        if kind == "ytdlp":
            audio_only = self.settings["format"] == "audio"
            format_name = CONFIG.YTDLP_AUDIO_FORMAT if audio_only else CONFIG.YTDLP_FORMAT
        else:
            audio_only = False
            format_name = "direct"

        job = {
            "url": url,
            "kind": kind,
            "audio_only": audio_only,
            "format": format_name,
            "max_bytes": self.max_bytes(),
            "note": note_text,
            "chat_id": chat_id,
            "user_id": user_id,
            "cancel_event": threading.Event(),
        }
        task = asyncio.get_running_loop().create_task(self._run_job(job))
        self.jobs[chat_id] = {"task": task, "cancel_event": job["cancel_event"]}
        return True

    # -- job execution ---------------------------------------------------
    async def _run_job(self, job):
        chat_id = job["chat_id"]
        user_id = job["user_id"]
        try:
            async with self.limit(user_id):
                if job["cancel_event"].is_set():
                    raise downloader.DownloadError("download cancelled")
                if job["kind"] == "direct":
                    await self._run_direct(job)
                else:
                    await self._run_ytdlp(job)
        except downloader.DownloadError as exc:
            await self._send(chat_id, self.translate("download_failed", error=str(exc)))
        except asyncio.CancelledError:
            job["cancel_event"].set()
            raise
        except Exception as exc:
            await self._send(chat_id, self.translate("download_failed", error=str(exc)))
        finally:
            entry = self.jobs.get(chat_id)
            if entry and entry.get("task") is asyncio.current_task():
                self.jobs.pop(chat_id, None)

    def _get_stats(self):
        if "stats" not in self.data:
            self.data["stats"] = StatsDB()
        return self.data["stats"]

    def _record(self, job, filename, size, kind):
        try:
            self._get_stats().record(job["chat_id"], filename, size, kind)
        except Exception:
            pass

    async def _send(self, chat_id, text):
        await self.bot.send_message(chat_id, text)

    async def _send_downloaded_file(self, job, path, filename, size, kind):
        upload_limit = CONFIG.TELEGRAM_UPLOAD_LIMIT_MB * 1024 * 1024
        if size > upload_limit:
            raise downloader.DownloadError(
                "download completed, but Telegram Bot API upload limit is about {} MB; "
                "reduce /set max or configure an authorized local Telegram Bot API server"
                .format(CONFIG.TELEGRAM_UPLOAD_LIMIT_MB)
            )
        with open(path, "rb") as media:
            await self.bot.send_document(
                chat_id=job["chat_id"],
                document=media,
                filename=filename,
                caption=(job["note"] or "")[:1024],
                read_timeout=120,
                write_timeout=120,
                connect_timeout=30,
                pool_timeout=30,
            )
        await self._send(
            job["chat_id"],
            self.translate("download_complete", file=filename, size=format_size(size)),
        )
        self._record(job, filename, size, kind)

    async def _run_direct(self, job):
        status = await self.bot.send_message(
            chat_id=job["chat_id"],
            text=self.translate("download_started", title=job["note"]),
        )
        url_name = os.path.basename(urlparse(job["url"]).path)
        filename = downloader.safe_filename(url_name, "download")
        suffix = os.path.splitext(filename)[1][:12]
        with tempfile.TemporaryDirectory(prefix="dw_direct_") as work_dir:
            dest = os.path.join(work_dir, "download" + suffix)
            size = await asyncio.to_thread(
                downloader.download_direct,
                job["url"],
                dest,
                job["max_bytes"],
                None,
                None,
                job["cancel_event"],
            )
            await self._send_downloaded_file(job, dest, filename, size, "direct")
        try:
            await self.bot.delete_message(chat_id=job["chat_id"], message_id=status.message_id)
        except Exception:
            pass

    async def _run_ytdlp(self, job):
        loop = asyncio.get_running_loop()
        work_dir = tempfile.mkdtemp(prefix="dw_ytdlp_")
        status = await self.bot.send_message(
            chat_id=job["chat_id"],
            text=self.translate("download_started", title=job["note"]),
        )
        status_id = status.message_id
        last_update = [0.0]

        def report(downloaded, total):
            now = time.monotonic()
            if now - last_update[0] < 3 and downloaded < total:
                return
            last_update[0] = now
            pct = min(100, int(100 * downloaded / total)) if total else 0
            text = self.translate(
                "download_progress",
                pct=pct,
                size="{} of {}".format(format_size(downloaded), format_size(total)),
            )
            future = asyncio.run_coroutine_threadsafe(
                self.bot.edit_message_text(chat_id=job["chat_id"], message_id=status_id, text=text),
                loop,
            )
            # Consume exceptions so Telegram's "message is not modified" response
            # does not become an unobserved future warning.
            future.add_done_callback(lambda result: result.exception() if not result.cancelled() else None)

        hook = downloader.make_progress_hook(report)
        try:
            output = await asyncio.to_thread(
                downloader.run_ytdlp,
                job["url"],
                work_dir,
                job["format"],
                job["audio_only"],
                job["max_bytes"],
                hook,
                job["cancel_event"],
                CONFIG.COOKIES_FILE,
            )
            filename = downloader.safe_filename(os.path.basename(output), "download")
            output_size = os.path.getsize(output)
            await self._send_downloaded_file(job, output, filename, output_size, "ytdlp")
        finally:
            downloader.cleanup_path(work_dir)


# ---------------------------------------------------------------------------
# command handlers
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    await update.message.reply_text(controller.translate("start"))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    await update.message.reply_text(controller.translate("help"))


async def set_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    args = context.args
    if not args:
        await update.message.reply_text(controller.translate("usage"))
        return
    if args[0] == "format" and len(args) > 1:
        fmt = args[1].lower()
        if fmt not in ("video", "audio"):
            await update.message.reply_text(controller.translate("invalid_format"))
            return
        controller.settings["format"] = fmt
        await update.message.reply_text(controller.translate("set_format", fmt=fmt))
    elif args[0] == "max" and len(args) > 1:
        try:
            value = int(args[1])
        except ValueError:
            await update.message.reply_text(controller.translate("invalid_max"))
            return
        if value < 1 or value > CONFIG.TELEGRAM_UPLOAD_LIMIT_MB:
            await update.message.reply_text(
                "Maximum size must be between 1 and {} MB for the configured Telegram Bot API.".format(
                    CONFIG.TELEGRAM_UPLOAD_LIMIT_MB
                )
            )
            return
        controller.settings["max_size_mb"] = value
        await update.message.reply_text(controller.translate("set_max", mb=value))
    else:
        await update.message.reply_text(controller.translate("usage"))


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    s = controller.settings
    text = controller.translate(
        "settings",
        fmt=s["format"],
        mb=s["max_size_mb"],
        cc=CONFIG.MAX_CONCURRENT,
        cpu=CONFIG.MAX_CONCURRENT_PER_USER,
    )
    await update.message.reply_text(text)


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    entry = controller.jobs.pop(update.effective_chat.id, None)
    if entry is None or entry.get("task") is None or entry["task"].done():
        await update.message.reply_text(controller.translate("cancel_none"))
        return
    entry["cancel_event"].set()
    await update.message.reply_text("Cancellation requested. The active transfer will stop safely.")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    stats = controller._get_stats().stats()
    by_kind = ", ".join(
        "{}={}".format(kind, count) for kind, count in sorted(stats["by_kind"].items())
    ) or "-"
    await update.message.reply_text(
        controller.translate("stats_total", total=stats["total"])
        + "\n"
        + controller.translate("stats_by_kind", by_kind=by_kind)
    )


async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    if not context.args or context.args[0] not in i18n.LANGUAGES:
        await update.message.reply_text(controller.translate("invalid_args"))
        return
    controller.settings["lang"] = context.args[0]
    await update.message.reply_text(controller.translate("lang_set", lang=context.args[0]))


# ---------------------------------------------------------------------------
# link processing
# ---------------------------------------------------------------------------

async def process_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    controller = get_controller(context)
    parsed = links.parse_link(text)
    urls = links.extract_urls(text)

    if parsed is None:
        if not urls:
            await update.message.reply_text(controller.translate("no_links"))
            return
        first = urls[0]
        if "diskwala.com" in first or first.startswith("diskwala://"):
            await update.message.reply_text(controller.translate("unsupported_link", text=first))
            return
        # Generic URL: hand it to the yt-dlp based downloader.
        kind = "direct" if downloader.looks_like_direct_file_url(first) else "ytdlp"
        if not controller.enqueue(update, first, kind, "file: {}".format(first)):
            await update.message.reply_text("A download is already active in this chat. Use /cancel before starting another.")
        return

    if parsed.is_diskwala:
        try:
            kind, entity, media_url = await controller.resolve_link(parsed)
        except Exception as exc:
            await update.message.reply_text(
                controller.translate("diskwala_resolver_error", error=str(exc))
            )
            return

        desc = "{}: {}".format(entity.get("id") or "-", entity.get("name") or "-")
        await update.message.reply_text(controller.translate("link_resolved", desc=desc))

        if kind == "file":
            info = controller.translate(
                "file_resolved",
                name=entity.get("name") or "-",
                type=entity.get("type") or "-",
                size=format_size(entity.get("size")) if entity.get("size") is not None else "-",
            )
            await update.message.reply_text(info)
            if media_url:
                if not controller.enqueue(update, media_url, "direct", info):
                    await update.message.reply_text("A download is already active in this chat. Use /cancel before starting another.")
            else:
                await update.message.reply_text(controller.translate("diskwala_file_app_gated"))
        # creator / playlist: metadata already shown.


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    stripped = text.strip()
    if stripped.startswith("/"):
        await handle_command(update, context, stripped)
    elif stripped.lower() in ("cancel", "stop"):
        await cancel_command(update, context)
    else:
        await process_text(update, context, text)


async def handle_command(update: Update, context: ContextTypes.DEFAULT_TYPE, text):
    if not is_allowed(update):
        await update.message.reply_text("unauthorized")
        return
    parts = text.split(None, 1)
    command = parts[0].lower()
    args = parts[1:]
    handlers = {
        "start": start,
        "help": help_command,
        "set": set_command,
        "settings": settings_command,
        "cancel": cancel_command,
        "stats": stats_command,
        "lang": lang_command,
    }
    handler = handlers.get(command)
    if handler is not None:
        await handler(update, context)
        return
    if command in ("link", "download"):
        await process_text(update, context, " ".join(args))
        return
    controller = get_controller(context)
    await update.message.reply_text(controller.translate("usage"))
