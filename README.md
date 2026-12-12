# DiskWala RE — Link Compatibility Workspace

This repository contains evidence-based analysis of the supplied DiskWala APK and standalone Android/Kotlin helpers for the link patterns identified in that analysis.

> **Source limitation:** the supplied `DiskWala.7z` contains the APK, decoded manifest, extracted strings/classes, report, parser scripts and a small number of decompiled Java files. It does not contain the original Gradle project, Kotlin/Java application source, navigation graph, UI source, or full implementation. The helper code is therefore not yet wired into the app, and this repository cannot currently produce a complete APK.

## Included

- `docs/deep-link-analysis.md` — observed intent filters, routes, and verification constraints.
- `docs/INTEGRATION.md` — integration steps once the authorized source project is supplied.
- `app/src/main/java/.../DiskWalaLinkResolver.kt` — parser for `app`, `creator`, and `playlist` links with 24-hex IDs.
- `app/src/main/java/.../DiskWalaIncomingIntentResolver.kt` — incoming App Link/custom link, FCM extra, local-video, and launcher classification.
- `app/src/main/java/.../ExternalLinkOpener.kt` — Custom Tabs/browser fallback for HTTP(S) URLs.
- `app/src/test/.../DiskWalaLinkResolverTest.kt` — route validation tests.
- `docs/RE_FINDINGS.md` — consolidated RE evidence (APK facts, link forms, live API contract, CDN signature constraint).
- `bot/` — Telegram downloader bot built on the same link support (Python, python-telegram-bot + yt-dlp). See `bot/README.md`.

## Telegram downloader bot

`bot/` contains a Python Telegram bot that supports the link forms found in
the APK analysis (DiskWala `app`/`creator`/`playlist` links with 24-hex ids,
`diskwala://` scheme, and `dskw.us/<code>` / `diskwala.com/c/<code>` short
links) plus generic video/file URLs through `yt-dlp`. Details: `bot/README.md`.

## Safety and capability boundaries

These helpers do not impersonate the official application or bypass signing, Play Integrity, PairIP, account, subscription, domain-association, or backend checks. A link can be parsed locally while its destination still requires legitimate server authorization.

## Build status

This is not a complete Android app yet. Supply the authorized Android Studio source project to integrate the resolver with real navigation and data APIs, run Gradle tests, and build an APK.
