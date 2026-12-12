import functools
import threading
import http.server

import pytest

from diskwala_bot import downloader
from diskwala_bot.downloader import DownloadError


def test_build_ytdlp_options_video():
    opts = downloader.build_ytdlp_options("bestvideo*+bestaudio/best", False, "outtmpl")
    assert opts["format"] == "bestvideo*+bestaudio/best"
    assert opts["merge_output_format"] == "mp4"
    assert opts["outtmpl"] == "outtmpl"


def test_build_ytdlp_options_audio():
    opts = downloader.build_ytdlp_options("ba", True, "outtmpl")
    assert opts["format"] == "ba"
    assert opts["postprocessors"][0]["key"] == "FFmpegExtractAudio"


def test_pick_output_prefers_merged(tmp_path):
    (tmp_path / "a.mp4").write_bytes(b"x")
    (tmp_path / "a.webm").write_bytes(b"y" * 10)
    out = downloader._pick_output(str(tmp_path), audio_only=False, merge_output_format="mp4")
    assert out.endswith("a.mp4")


def test_download_direct_with_local_server(tmp_path):
    payload = b"hello world" * 10
    file_path = tmp_path / "data.bin"
    file_path.write_bytes(payload)

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        url = "http://127.0.0.1:{}/data.bin".format(port)
        dest = tmp_path / "out.bin"
        size = downloader.download_direct(url, str(dest), max_bytes=100000)
        assert size == len(payload)
        assert dest.read_bytes() == payload
    finally:
        server.shutdown()


def test_download_direct_respects_max_bytes(tmp_path):
    file_path = tmp_path / "data.bin"
    file_path.write_bytes(b"x" * 500)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        url = "http://127.0.0.1:{}/data.bin".format(port)
        dest = tmp_path / "out.bin"
        with pytest.raises(DownloadError):
            downloader.download_direct(url, str(dest), max_bytes=10)
    finally:
        server.shutdown()
