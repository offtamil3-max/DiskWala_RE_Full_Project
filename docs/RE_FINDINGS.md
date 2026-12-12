# RE findings relevant to the Telegram downloader bot

This document records the evidence gathered from the supplied APK and from
live probing of the DiskWala service. It is the basis for the link support
implemented in `bot/`.

## APK facts

* Source APK: `/data/user/0/ai.antigem/files/home/.antigem/uploads/e2beae99210f4df5/DiskWala_base.apk`
* SHA-256: `0072dbc7e611b565185d8114b8565d62c6af104b2001d34314e57271c52d1d00`
* Package: `com.diskwalaapp`, versionName `27.8`, versionCode `373`
* minSdk 28, targetSdk 36
* Signed with v2+v3 signers; self-consistent, source stamp present

## Manifest route evidence

From the decoded manifest:

* Verified HTTPS App Links on `www.diskwala.com` for path prefixes
  `/app/`, `/creator/`, `/playlist/` (`autoVerify=true`)
* Custom scheme `diskwala://` (unverified filter)
* Local media intents: `content://` / `file://` with `video/*`

Extracted URL pattern (from decompiled intent handling):

```
(?i:https?://(?:www\.)?diskwala\.com/|diskwala://)(app|creator|playlist)/([a-fA-F0-9]{24})/?(?:[?#]*)?(?:#.*)?
```

## Live service behavior (probed)

Public API base: `https://udapi.diskwala.com/api/v1/`

Endpoints used by the bot:

| Method | Path | Body | Response |
| --- | --- | --- | --- |
| GET | `/public/c/{code}` | – | `{"id": "<24-hex>"}` (resolves short links) |
| POST | `/file/temp_info` | `{"id": "<24-hex>"}` | `{"fileInfo": {"_id", "extension", "name", "size", "type"}, "uploader": {"_id", "name", ...}}` |
| POST | `/file/creator_info` | `{"id": "<24-hex>"}` | creator object |
| POST | `/file/playlist_info` | `{"id": "<24-hex>"}` | playlist object |

Example (live, 2026-12-12):

```json
POST https://udapi.diskwala.com/api/v1/file/temp_info
{"id":"6aa325f206ba7ea03d1e7718"}

{"fileInfo":{"_id":"6aa325f206ba7ea03d1e7718","extension":"mp4","name":"...","size":99350542,"type":"video/mp4"},"uploader":{"_id":"66a61345d9bb54e96c35db63","name":"..."}}
```

Notes:

* Unknown ids return `File Not Found` / `Creator Not Found` / `Playlist Not Found`
  (HTTP 404) or `File Not Live` for known-but-not-live files.
* The service masks file/creator names (server-side censoring).
* No download URL is exposed by the public API; `extract_media_url` only
  accepts known URL-ish keys (`url`, `link`, `file_url`, `download_url`,
  `downloadUrl`, `s3_url`, `mediaUrl`, ...). Unrelated strings such as the
  uploader avatar (`p_p`) are ignored.

Short links:

* `https://dskw.us/<code>` -> `301` -> `https://www.diskwala.com/c/<code>`
* The `/c/<code>` page calls `GET /public/c/<code>` and redirects to
  `/creator/{id}`.

## CDN signature constraint

File content is served from signed DiskWala CDN hosts (discovered via
Certificate Transparency, e.g. `dw2in.diskwala.com`,
`s3dwfubotmark1.diskwala.com`). Requests without the required
`x-dw-sig` header are rejected:

```
HTTP/2 403
x-dw-sig: missing
This link has expired. Open the file in the DiskWala app again.
```

The signing secret is inside PairIP-protected code and is not recoverable
from the supplied APK (the base APK has no native `lib/` and the `.iap`
assets are encrypted). The bot therefore does not forge CDN signatures;
it downloads files only when a signed media URL is exposed by an API
response.

## PairIP limitation

The app business logic (extraction endpoints, supported-site list, download
flow) is not recoverable statically: the DEX files are obfuscated and the
`.iap` assets are encrypted. Hence the bot supports the link forms that are
observable (deep links + short links + generic video URLs via yt-dlp) and
does not claim to replicate app-only behavior (signature-gated downloads).

## Bot scope mapping

| App/Web link | Bot behavior |
| --- | --- |
| `diskwala.com/app|creator|playlist/<24-hex>` | Resolve via public API, show metadata; if a media URL is exposed, download it; otherwise report app-gated |
| `dskw.us/<code>`, `diskwala.com/c/<code>` | Resolve short code, then treat as creator link |
| Generic video/file URL | yt-dlp download (video merge to mp4, or audio-only to mp3) |
