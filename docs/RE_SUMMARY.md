# DiskWala APK — Reverse-engineering summary

## Scope and source

This summary is based on the supplied DiskWala base APK analysis bundle, decoded manifest, extracted DEX/string inventories, and the decompiled Java files present in the bundle. It is a static analysis of the supplied base APK, not a complete recovery of the app's encrypted business logic.

## APK and package observations

- Package namespace observed in decompiled classes: `com.diskwalaapp`.
- Main activity: `com.diskwalaapp.app.MainActivity`.
- Application code is protected with PairIP; 26 encrypted `.iap` assets were identified.
- The supplied base APK did not contain the PairIP native runtime library needed by the protected VM.
- Eight DEX files were inventoried; the analysis bundle reports 64,493 unique classes and 252,725 extracted unique strings.
- 31 Java source files were produced from the app/PairIP classes available for decompilation.

## Link and intent behavior evidenced in the bundle

The decoded manifest declares:

- Launcher intent: `MAIN` / `LAUNCHER`.
- Verified HTTPS App Links for `www.diskwala.com`, with `autoVerify=true` and path prefixes `/app/`, `/creator/`, and `/playlist/`.
- A browsable `diskwala://` custom scheme without a host restriction in the manifest filter.
- Local media handling for `content://` and `video/*`.

The extracted URL matcher is:

```regex
(?i:https?://(?:www\\.)?diskwala\\.com/|diskwala://)(app|creator|playlist)/([a-fA-F0-9]{24})/?(?:\\?[^#]*)?(?:#.*)?
```

It identifies the `app`, `creator`, and `playlist` route families with 24-hex IDs. It accepts HTTP or HTTPS and optional `www.` at the matcher level; this is distinct from Android's verified App Link declaration, which is HTTPS on `www.diskwala.com`.

The decompiled `MainActivity` handles incoming intents in both `onCreate()` and `onNewIntent()`. The FCM messaging service reads a `link` or `url` value and builds a `VIEW` intent with the `diskwala.deepLink` extra.

## Other recovered architecture signals

- Backend base URL strings: `https://api.diskwala.com/api/v1/` and `https://api.diskwala.com/api/v2/android/`.
- Room database version 2; observed tables include `recent_files`, `recent_creators`, and `downloads`.
- Download implementation includes queue/resume behavior, temporary `.part` files, MediaStore/SAF destinations, and path/authority validation.
- Player-related components indicate libVLC and Media3/ExoPlayer integration.
- Billing, Play Integrity, Firebase Messaging/Analytics/Crashlytics, and multiple advertising SDKs were inventoried.

## What this project now implements

This repository contains standalone Kotlin helpers for:

1. Parsing the observed app/creator/playlist URL families and validating 24-hex IDs.
2. Classifying incoming app/custom links, the FCM `diskwala.deepLink` extra, local video intents, and normal launches.
3. Opening ordinary HTTP(S) links in Custom Tabs with browser fallback.
4. Unit-test cases for supported and rejected URL shapes.

## Limitations and next required input

- The actual route-to-screen navigation and API fetch implementation remains protected/unavailable in the supplied bundle.
- Domain-verified App Links require the domain owner to authorize the app's real package and signing certificate in `/.well-known/assetlinks.json`.
- This repository does not contain the original Gradle project, full app source, navigation graph, or UI code.
- The helper files have not yet been integrated into the original app, and no installable APK has been built.
- To complete integration and build/test the app, provide the authorized Android Studio project including Gradle files, manifest, MainActivity, navigation, and relevant ViewModels/data layer.
