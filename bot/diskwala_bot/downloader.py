"""Download helpers: direct URL download and yt-dlp based video extraction."""

import os
import glob

import httpx

from .config import CONFIG


class DownloadError(Exception):
    """Raised when a download cannot be completed."""


def download_direct(url, dest, max_bytes=None, timeout=None):
    """Stream ``url`` to ``dest``. Returns the number of bytes written.

    Raises DownloadError on HTTP errors, redirects problems or when the
    size limit is exceeded.
    """
    timeout = timeout if timeout is not None else 60
    max_bytes = max_bytes if max_bytes is not None else CONFIG.MAX_FILE_SIZE_BYTES

    try:
        with httpx.Client(timeout=timeout) as client:
            with client.stream("GET", url) as response:
                if response.status_code != 200:
                    raise DownloadError("HTTP {}".format(response.status_code))
                total_header = response.headers.get("content-length")
                if total_header and total_header.isdigit():
                    total = int(total_header)
                    if max_bytes is not None and total > max_bytes:
                        raise DownloadError("file exceeds max size ({} bytes)".format(max_bytes))
                size = 0
                with open(dest, "wb") as handle:
                    for chunk in response.iter_bytes(chunk_size=1 << 20):
                        size += len(chunk)
                        if max_bytes is not None and size > max_bytes:
                            raise DownloadError("file exceeds max size")
                        handle.write(chunk)
    except httpx.HTTPError as exc:
        raise DownloadError("network error: {}".format(exc)) from exc

    return size


def build_ytdlp_options(format_name, audio_only, outtmpl):
    """Build the yt-dlp options dictionary."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "outtmpl": outtmpl,
        "format": "ba" if audio_only else format_name,
    }
    if audio_only:
        # Extract audio to mp3 via ffmpeg post-processing.
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    else:
        if "bestvideo" in format_name and "bestaudio" in format_name:
            # Merge the video and audio streams into a single mp4.
            opts["merge_output_format"] = "mp4"
    return opts


def make_progress_hook(report):
    """Create a yt-dlp progress hook that feeds bytes/totals to ``report``."""

    def hook(status_dict):
        if status_dict.get("status") != "downloading":
            return
        progress = status_dict.get("progress") or {}
        total = progress.get("total")
        downloaded = progress.get("downloaded")
        if not total or not downloaded:
            return
        report.update(downloaded, total)

    return hook


def _pick_output(work_dir, audio_only, merge_output_format):
    """Choose the final output file inside ``work_dir``."""
    files = glob.glob(os.path.join(work_dir, "*"))
    if not files:
        raise DownloadError("yt-dlp produced no output file")

    if audio_only:
        mp3 = [f for f in files if f.endswith(".mp3")]
        if mp3:
            return mp3[0]
    if merge_output_format:
        ext = "." + merge_output_format.split(".")[-1]
        merged = [f for f in files if f.endswith(ext)]
        if merged:
            return merged[0]
    # Otherwise the most recently modified (or largest) file.
    return max(files, key=lambda f: (os.path.getmtime(f), os.path.getsize(f)))


def run_ytdlp(url, work_dir, format_name, audio_only=False, max_bytes=None,
               progress_hook=None):
    """Download ``url`` with yt-dlp into ``work_dir``.

    Returns the path of the final file.
    """
    from yt_dlp import YoutubeDL

    max_bytes = max_bytes if max_bytes is not None else CONFIG.MAX_FILE_SIZE_BYTES
    os.makedirs(work_dir, exist_ok=True)
    outtmpl = os.path.join(work_dir, "%(id)s.%(ext)s")

    opts = build_ytdlp_options(format_name, audio_only, outtmpl)
    if progress_hook is not None:
        opts["progress_hooks"] = [progress_hook]

    try:
        with YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
    except Exception as exc:  # yt-dlp raises a wide variety of errors
        raise DownloadError("yt-dlp failed: {}".format(exc)) from exc

    merge_output_format = opts.get("merge_output_format")
    output = _pick_output(work_dir, audio_only, merge_output_format)
    size = os.path.getsize(output)
    if max_bytes is not None and size > max_bytes:
        raise DownloadError("file exceeds max size ({} bytes)".format(max_bytes))
    return output
