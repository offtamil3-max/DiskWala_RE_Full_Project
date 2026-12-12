"""Client for the public, unauthenticated DiskWala API endpoints that back
the share links (app/creator/playlist) and the short-link resolver.

Verified against the live service (evidence recorded in
docs/RE_FINDINGS.md):
* ``GET  /public/c/{code}`` -> ``{"id": "..."}`` (resolves short links)
* ``POST /file/temp_info`` with ``{"id": "<24-hex>"}``
  -> ``{"fileInfo": {...}, "uploader": {...}}``
* ``POST /file/creator_info`` with ``{"id": "<24-hex>"}``
* ``POST /file/playlist_info`` with ``{"id": "<24-hex>"}``
"""

import re

import httpx

from .config import CONFIG

HEX24_RE = re.compile(r"^[0-9a-fA-F]{24}$")


class APIError(Exception):
    """Raised when the DiskWala API returns an error or invalid data."""


URL_KEYS = {
    "url",
    "link",
    "file_url",
    "fileUrl",
    "download_url",
    "downloadUrl",
    "s3_url",
    "s3Url",
    "media_url",
    "mediaUrl",
    "src",
    "source",
    "path",
    "href",
}


def extract_media_url(data):
    """Return the first file-media URL found in an API response, if any.

    Only values under known URL-ish keys are considered, so unrelated
    strings (e.g. uploader profile pictures) are ignored.
    """
    urls = []

    def walk(node, key=None):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in URL_KEYS and isinstance(v, str) and v.startswith(("http://", "https://")):
                    urls.append(v)
                walk(v, k)
        elif isinstance(node, list):
            for item in node:
                walk(item, key)
        elif isinstance(node, str) and key in URL_KEYS and node.startswith(("http://", "https://")):
            urls.append(node)

    walk(data)
    return urls[0] if urls else None


def normalize_file_info(data):
    """Normalize a ``file/temp_info`` response into a flat entity."""
    info = data.get("fileInfo") or {}
    uploader = data.get("uploader") or {}
    ident = info.get("_id") or info.get("id")
    return {
        "kind": "file",
        "id": ident,
        "name": info.get("name"),
        "type": info.get("type"),
        "extension": info.get("extension"),
        "size": info.get("size"),
        "uploader": uploader.get("name"),
    }


class DiskWalaAPI:
    """Thin wrapper around the public DiskWala API."""

    def __init__(self, base_url=None, client=None, timeout=20.0):
        self.base_url = (base_url or "https://udapi.diskwala.com/api/v1/").rstrip("/")
        if client is None:
            self.client = httpx.Client(timeout=timeout)
        else:
            self.client = client
        self.timeout = timeout

    # -- low level -----------------------------------------------------
    def _request(self, method, path, json_body=None, params=None):
        url = self.base_url + path
        try:
            if method == "GET":
                response = self.client.get(url, params=params)
            else:
                response = self.client.post(url, json=json_body)
        except httpx.HTTPError as exc:
            raise APIError("network error: {}".format(exc)) from exc

        if response.status_code >= 400:
            try:
                payload = response.json()
                message = payload.get("message") or payload.get("error") or "HTTP {}".format(response.status_code)
            except Exception:
                message = "HTTP {}".format(response.status_code)
            raise APIError(message)

        try:
            return response.json()
        except Exception as exc:
            raise APIError("invalid JSON response") from exc

    # -- endpoints -----------------------------------------------------
    def resolve_short(self, code):
        """Resolve a short code (dskw.us/<code> / diskwala.com/c/<code>)."""
        data = self._request("GET", "/public/c/{}".format(code))
        if not isinstance(data, dict) or not data.get("id"):
            raise APIError("short code did not resolve")
        return data["id"]

    def file_info(self, ident):
        """Fetch file metadata for a 24-hex id."""
        if not HEX24_RE.match(ident or ""):
            raise APIError("invalid file id")
        data = self._request("POST", "/file/temp_info", json_body={"id": ident})
        if not isinstance(data, dict) or not data.get("fileInfo"):
            raise APIError("file not found")
        return data

    def creator_info(self, ident):
        if not HEX24_RE.match(ident or ""):
            raise APIError("invalid creator id")
        data = self._request("POST", "/file/creator_info", json_body={"id": ident})
        if not isinstance(data, dict) or not data.get("_id"):
            raise APIError("creator not found")
        return data

    def playlist_info(self, ident):
        if not HEX24_RE.match(ident or ""):
            raise APIError("invalid playlist id")
        data = self._request("POST", "/file/playlist_info", json_body={"id": ident})
        if not isinstance(data, dict) or not data.get("_id"):
            raise APIError("playlist not found")
        return data

    # -- link resolution -----------------------------------------------
    def resolve_link(self, parsed):
        """Resolve a parsed :class:`~diskwala_bot.links.ParsedLink`.

        Returns ``(kind, entity, media_url)``.
        """
        from .links import ParsedLink  # local import avoids cycle at load

        if parsed.route == "short":
            ident = self.resolve_short(parsed.ident)
            parsed = ParsedLink(route="creator", ident=ident, url=parsed.url)

        if parsed.route == "app":
            data = self.file_info(parsed.ident)
            return "file", normalize_file_info(data), extract_media_url(data)
        if parsed.route == "creator":
            data = self.creator_info(parsed.ident)
            entity = {"id": data.get("_id"), "name": data.get("name")}
            return "creator", entity, extract_media_url(data)
        if parsed.route == "playlist":
            data = self.playlist_info(parsed.ident)
            entity = {"id": data.get("_id"), "name": data.get("name")}
            return "playlist", entity, extract_media_url(data)
        raise APIError("unsupported diskwala route: {}".format(parsed.route))

    def close(self):
        if hasattr(self.client, "close"):
            self.client.close()


def make_api():
    """Create a shared API client using the configured public API endpoint."""
    return DiskWalaAPI(base_url=CONFIG.DISKWALA_API_BASE, timeout=CONFIG.API_TIMEOUT)
