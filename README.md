# DiskWala RE — Link Compatibility Workspace

This repository contains the static-analysis evidence recovered from the supplied DiskWala 27.8 base APK and a safe, standalone deep-link routing helper.

> **Important source limitation:** the supplied `DiskWala.7z` is a reverse-engineering bundle, not the original Android Studio project. It contains the APK, decoded manifest, extracted strings/classes, a report, parser scripts and a small set of decompiled Java files. It does **not** contain Gradle files, Kotlin/Java application source, navigation graph, UI source, or the original app's complete implementation. Therefore the helper here is not yet wired into the original app and no APK can be built from this repository as-is.

## What is included

- `docs/deep-link-analysis.md` — confirmed link patterns and constraints from the supplied analysis bundle.
- `app/src/main/java/com/offtamil3/diskwalalinkhelper/links/DiskWalaLinkResolver.kt` — strict parser for the three observed content route types (`app`, `creator`, `playlist`) with 24-hex IDs.
- `app/src/main/java/com/offtamil3/diskwalalinkhelper/links/ExternalLinkOpener.kt` — Android Custom Tabs / browser fallback helper.
- `docs/INTEGRATION.md` — integration requirements and domain-verification notes.

## What this does not do

- It does not impersonate the official application or bypass its signing, Play Integrity, PairIP, account, subscription, or backend checks.
- It does not make the official domain authorize a different package/signing certificate.
- It does not recover the encrypted application business logic.
- It does not contain the official app's UI or backend implementation.

## Build status

This is an integration component, not a complete Android app. To integrate and build it, provide the legitimate Android Studio source project that you own or are authorized to modify. The package name, signing certificate, navigation destinations, and domain association must be configured for that app.
