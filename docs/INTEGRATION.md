# Integration checklist

The link helpers are standalone Kotlin source files. They are not yet wired into the official application's UI because the supplied archive is an APK reverse-engineering bundle, not the original Android Studio project.

## Source files required for a complete app integration

Please provide the authorized Android Studio project containing at least:

- `settings.gradle` / `settings.gradle.kts`
- root and app `build.gradle` / `build.gradle.kts`
- Gradle wrapper (`gradlew`, `gradle/wrapper/`)
- `app/src/main/AndroidManifest.xml`
- `MainActivity` and the navigation / ViewModel source

## Suggested host-app wiring

1. Call `DiskWalaIncomingIntentResolver.resolve(intent)` from both `onCreate()` and `onNewIntent()`.
2. For `Incoming.DeepLink`, map `APP`, `CREATOR`, and `PLAYLIST` to the host app's own screens and data layer.
3. For `Incoming.LocalVideo`, pass the URI to the existing local media player.
4. For `Incoming.External`, call `ExternalLinkOpener.open(context, uri.toString())` only for HTTP(S) URIs. For unsupported schemes, show a safe unsupported-link message rather than launching arbitrary handlers.
5. Handle `Incoming.Home` and `Incoming.Invalid` explicitly.

Add AndroidX Browser to the app module using the version selected by that project's dependency management before using `ExternalLinkOpener`.

## Verified App Links

The official manifest's verified host is `www.diskwala.com`, but the domain owner must authorize the app's actual application ID and release certificate in `https://www.diskwala.com/.well-known/assetlinks.json`. Do not copy the official app identity or signing fingerprint into a different app. If you own the domain, publish the association for your own package and certificate.

## Validation cases

- `https://www.diskwala.com/app/0123456789abcdef01234567` → `DeepLink(APP, …)`
- `https://diskwala.com/creator/0123456789abcdef01234567?ref=share` → `DeepLink(CREATOR, …)` (route parser support; not proof of verified App Links)
- `http://www.diskwala.com/playlist/0123456789abcdef01234567` → `DeepLink(PLAYLIST, …)` (route parser support; not proof of verified App Links)
- `diskwala://playlist/0123456789abcdef01234567` → `DeepLink(PLAYLIST, …)`
- `content://…` with `video/*` → `LocalVideo`
- Unknown host, unsupported path, malformed ID, or unsupported scheme → never treated as an internal content route.
