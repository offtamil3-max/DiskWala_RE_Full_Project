# Deep-link findings from the supplied APK analysis

## Confirmed from the supplied evidence

The decoded manifest and decompiled `MainActivity` show these incoming intent families:

1. Launcher: `MAIN` / `LAUNCHER`.
2. Verified HTTPS App Links (`autoVerify=true`) for **`www.diskwala.com`** with path prefixes:
   - `/app/`
   - `/creator/`
   - `/playlist/`
3. Unverified custom scheme: `diskwala://` (the manifest filter has no host restriction).
4. Local media intents: `content://` or `file://` with `video/*` (or a missing MIME type).
5. FCM notification data can carry a `link` or `url`; the notification intent also includes `diskwala.deepLink`.

The extracted URL-pattern string is:

```regex
(?i:https?://(?:www\\.)?diskwala\\.com/|diskwala://)(app|creator|playlist)/([a-fA-F0-9]{24})/?(?:\\?[^#]*)?(?:#.*)?
```

This is evidence for the three route families, an optional `www.` host prefix in the app's URL matcher, `http` or `https` in that matcher, and a 24-hex identifier. It does **not** mean HTTP URLs are verified Android App Links. The manifest's `autoVerify` filter is HTTPS on `www.diskwala.com` only.

`MainActivity` calls its intent handler from both `onCreate()` and `onNewIntent()`. The handler inspects `Intent.dataString`; the messaging service creates a `VIEW` intent and stores the selected link in `diskwala.deepLink` as well. The helper in this repository supports the extra as a fallback for host-app integration.

## Domain verification constraint

Verified App Links require the website owner to publish a matching Digital Asset Links file at:

`https://www.diskwala.com/.well-known/assetlinks.json`

The domain owner must authorize the app's real application ID and signing-certificate SHA-256 fingerprint. An APK-only edit cannot create that authorization. Re-signing changes the certificate identity.

## Implemented in this repository

- `DiskWalaLinkResolver`: recognizes only `app`, `creator`, and `playlist` routes with 24 hexadecimal ID characters; preserves the original URI including query and fragment.
- `DiskWalaIncomingIntentResolver`: classifies incoming content routes, FCM deep-link extra fallback, local video intents, and ordinary launch intents.
- `ExternalLinkOpener`: opens ordinary HTTP(S) URLs using AndroidX Custom Tabs, then falls back to the default browser.
- Unit tests cover the observed route forms and malformed/untrusted inputs.

## Still not recoverable from this bundle

- The encrypted app's actual route-to-screen navigation implementation.
- The server API contract and content-fetch flow for app, creator, and playlist IDs.
- Whether each link requires a signed-in session, device attestation, subscription, or server-issued token.
- The original Android Studio source project needed to wire the helper into the real UI and build an APK.
