"""Robust download helpers for direct HTTP files and yt-dlp supported media.

DiskWala file links are downloaded only when its public API supplies a usable
media URL. This module never fabricates or bypasses DiskWala CDN signatures.
"""

import glob
import mimetypes
import os
import re
import shutil
import threading
from urllib.parse import unquote, urlparse

import httpx

from .config import CONFIG


class DownloadError(Exception):
    """Raised when a download cannot be completed."""


def safe_filename(value, fallback="download"):
    """Return a portable filename without path separators or control chars."""
    value = unquote(str(value or "")).replace("\\", "/").split("/")[-1]
    value = re.sub(r"[\x00-\x1f\x7f]", "", value)
    value = re.sub(r'[<>:"/\\\\|?*]', "_", value).strip(" .")
    if not value or value in (".", ".."):
        value = fallback
    return value[:180]


DIRECT_FILE_EXTENSIONS = {
    ".3gp", ".7z", ".aac", ".avi", ".bin", ".csv", ".doc", ".docx",
    ".flac", ".gif", ".gz", ".jpeg", ".jpg", ".m4a", ".m4v", ".mkv",
    ".mov", ".mp3", ".mp4", ".mpeg", ".mpg", ".ogg", ".pdf", ".png",
    ".ppt", ".pptx", ".rar", ".tar", ".txt", ".wav", ".webm", ".wma",
    ".wmv", ".xls", ".xlsx", ".zip",
}


def looks_like_direct_file_url(url):
    """Return True when a URL path has a known downloadable file extension."""
    try:
        return os.path.splitext(urlparse(str(url)).path.lower())[1] in DIRECT_FILE_EXTENSIONS
    except (TypeError, ValueError):
        return False


def filename_from_url(url, content_type=None):
    """Infer a reasonable filename from a URL and optional MIME type."""
    path_name = os.path.basename(urlparse(url).path)
    name = safe_filename(path_name, "")
    if name:
        return name
    extension = mimetypes.guess_extension((content_type or "").split(";")[0].strip()) or ""
    return "download" + extension


def _check_cancel(cancel_event):
    if cancel_event is not None and cancel_event.is_set():
        raise DownloadError("download cancelled")


def download_direct(url, dest, max_bytes=None, timeout=None, progress_callback=None,
                    cancel_event=None, headers=None):
    """Stream an HTTP(S) URL to disk and return bytes written.

    The destination is written atomically via a temporary .part file. A failed,
    oversized or cancelled transfer never leaves a partial destination behind.
    """
    parsed = urlparse(str(url))
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise DownloadError("only valid HTTP(S) download URLs are supported")

    max_bytes = max_bytes if max_bytes is not None else CONFIG.MAX_FILE_SIZE_BYTES
    timeout = timeout if timeout is not None else httpx.Timeout(60.0, connect=15.0)
    temp_dest = str(dest) + ".part"
    request_headers = {"User-Agent": "DiskWalaTelegramBot/1.0"}
    if headers:
        request_headers.update(headers)

    size = 0
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, headers=request_headers) as client:
            with client.stream("GET", url) as response:
                if response.status_code not in (200, 206):
                    raise DownloadError("download server returned HTTP {}".format(response.status_code))
                content_length = response.headers.get("content-length")
                total = int(content_length) if content_length and content_length.isdigit() else 0
                if max_bytes is not None and total > max_bytes:
                    raise DownloadError("file exceeds maximum size of {} bytes".format(max_bytes))

                with open(temp_dest, "wb") as handle:
                    for chunk in response.iter_bytes(chunk_size=256 * 1024):
                        _check_cancel(cancel_event)
                        if not chunk:
                            continue
                        size += len(chunk)
                        if max_bytes is not None and size > max_bytes:
                            raise DownloadError("file exceeds maximum size of {} bytes".format(max_bytes))
                        handle.write(chunk)
                        if progress_callback:
                            progress_callback(size, total)
                    handle.flush()
                    os.fsync(handle.fileno())

        _check_cancel(cancel_event)
        os.replace(temp_dest, dest)
        return size
    except DownloadError:
        raise
    except httpx.TimeoutException as exc:
        raise DownloadError("download timed out; try again") from exc
    except httpx.HTTPError as exc:
        raise DownloadError("network error while downloading: {}".format(exc)) from exc
    except OSError as exc:
        raise DownloadError("could not save downloaded file: {}".format(exc)) from exc
    finally:
        try:
            if os.path.exists(temp_dest):
                os.remove(temp_dest)
        except OSError:
            pass


def build_ytdlp_options(format_name, audio_only, outtmpl, max_bytes=None,
                        cookies_file=None, progress_hook=None, cancel_event=None):
    """Build conservative yt-dlp options for one media item."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "outtmpl": outtmpl,
        "format": (format_name or "bestaudio/best") if audio_only else (format_name or "best"),
        "noplaylist": True,
        "continuedl": True,
        "retries": 3,
        "fragment_retries": 3,
        "file_access_retries": 2,
        "socket_timeout": 30,
        "restrictfilenames": True,
        "windowsfilenames": True,
        "overwrites": False,
    }
    if max_bytes:
        opts["max_filesize"] = max_bytes
    if cookies_file and os.path.isfile(cookies_file):
        opts["cookiefile"] = cookies_file
    if progress_hook is not None:
        opts["progress_hooks"] = [progress_hook]
    if cancel_event is not None:
        def check_cancel(_status):
            _check_cancel(cancel_event)
        opts["progress_hooks"] = list(opts.get("progress_hooks", [])) + [check_cancel]

    if audio_only:
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    elif "bestvideo" in (format_name or "") and "bestaudio" in (format_name or ""):
        opts["merge_output_format"] = "mp4"
    return opts


def make_progress_hook(report):
    """Create a yt-dlp progress hook compatible with a report(downloaded,total)."""
    def hook(status_dict):
        if status_dict.get("status") != "downloading":
            return
        total = status_dict.get("total_bytes") or status_dict.get("total_bytes_estimate") or 0
        downloaded = status_dict.get("downloaded_bytes") or 0
        if total and report:
            report(downloaded, total)
    return hook


def _pick_output(work_dir, audio_only, merge_output_format):
    """Select the final media file, ignoring partial and sidecar files."""
    ignored = (".part", ".ytdl", ".json", ".description", ".jpg", ".png", ".webp")
    files = [
        path for path in glob.glob(os.path.join(work_dir, "*"))
        if os.path.isfile(path) and not path.endswith(ignored)
    ]
    if not files:
        raise DownloadError("yt-dlp did not produce a completed media file")

    if audio_only:
        mp3 = [path for path in files if path.lower().endswith(".mp3")]
        if mp3:
            return max(mp3, key=os.path.getmtime)
    if merge_output_format:
        ext = "." + merge_output_format.split(".")[-1]
        merged = [path for path in files if path.lower().endswith(ext)]
        if merged:
            return max(merged, key=os.path.getmtime)
    return max(files, key=lambda path: (os.path.getmtime(path), os.path.getsize(path)))


def run_ytdlp(url, work_dir, format_name, audio_only=False, max_bytes=None,
              progress_hook=None, cancel_event=None, cookies_file=None):
    """Download one supported media URL and return the completed file path."""
    from yt_dlp import YoutubeDL

    max_bytes = max_bytes if max_bytes is not None else CONFIG.MAX_FILE_SIZE_BYTES
    os.makedirs(work_dir, exist_ok=True)
    outtmpl = os.path.join(work_dir, "%(title).120B-%(id)s.%(ext)s")
    opts = build_ytdlp_options(
        format_name, audio_only, outtmpl, max_bytes=max_bytes,
        cookies_file=cookies_file or CONFIG.COOKIES_FILE,
        progress_hook=progress_hook, cancel_event=cancel_event,
    )

    try:
        _check_cancel(cancel_event)
        with YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
        _check_cancel(cancel_event)
    except DownloadError:
        raise
    except Exception as exc:
        raise DownloadError("media download failed: {}".format(exc)) from exc

    output = _pick_output(work_dir, audio_only, opts.get("merge_output_format"))
    size = os.path.getsize(output)
    if size <= 0:
        raise DownloadError("downloaded file is empty")
    if max_bytes is not None and size > max_bytes:
        raise DownloadError("file exceeds maximum size of {} bytes".format(max_bytes))
    return output


def cleanup_path(path):
    """Best-effort removal of a file or temporary directory."""
    if not path:
        return
    try:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
