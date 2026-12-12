# Integration checklist

The files in `app/src/main/.../links/` are a standalone helper. They are not wired into the original DiskWala app because the uploaded archive does not include its Android Studio source project.

## Required source files to integrate

Please provide the actual project containing at least:

- `settings.gradle` / `settings.gradle.kts`
- root and app `build.gradle` / `build.gradle.kts`
- `gradlew` and Gradle wrapper files
- `app/src/main/AndroidManifest.xml`
- `MainActivity` and the app's navigation / ViewModel source

Then the resolver can be called from the app's existing incoming-intent handler and each `ContentType` can be mapped to a real screen using the app's own supported data APIs.

## Domain verification

For verified HTTPS App Links, the domain owner must authorize the app's real application ID and signing certificate in `/.well-known/assetlinks.json`. Do not copy the official package identity or signing fingerprint into an unrelated app. If you control the domain, publish the correct association for your own package and release certificate.

## Dependency for Custom Tabs

Add AndroidX Browser to the app module using the current version selected by the app's dependency management, then call `ExternalLinkOpener.open(context, url)` for safe HTTPS/HTTP fallback URLs.

## Validation cases

- `https://www.diskwala.com/app/0123456789abcdef01234567` → `Content(APP, …)`
- `https://diskwala.com/creator/0123456789abcdef01234567?ref=share` → `Content(CREATOR, …)`
- `diskwala://playlist/0123456789abcdef01234567` → `Content(PLAYLIST, …)`
- Unknown host, unsupported path, malformed ID, or unsupported scheme → never treated as an internal content route.
