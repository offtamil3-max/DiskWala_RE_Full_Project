# Deep-link findings from the supplied APK analysis

## Evidence-backed observations

The decoded manifest and analysis report identify these `MainActivity` entry points:

1. Launcher: `MAIN` / `LAUNCHER`.
2. Verified web-link intent filter (`autoVerify=true`) for `https://www.diskwala.com` with path prefixes:
   - `/app/…`
   - `/creator/…`
   - `/playlist/…`
3. Custom scheme intent filter: `diskwala://…` (the manifest filter itself has no host restriction).
4. Local video content intents (`content://` with `video/*`).

The extracted string table also contains this route-shaped regular expression:

```regex
(?i:https?://(?:www\\.)?diskwala\\.com/|diskwala://)(app|creator|playlist)/([a-fA-F0-9]{24})/?(?:\\?[^#]*)?(?:#.*)?
```

This supports the route types and 24-hex identifier shape. It does not disclose the encrypted route-to-screen implementation or the server-side behavior for each identifier.

## Critical distinction

A manifest intent filter only declares that an app can receive a URI. Android verified App Links additionally require the website owner to publish a matching Digital Asset Links file at:

`https://www.diskwala.com/.well-known/assetlinks.json`

The website owner must authorize the app's actual package name and signing-certificate SHA-256 fingerprint. Changing only the APK cannot create that domain authorization. Re-signing an APK changes its certificate identity.

## What can be implemented locally

- Parse only the observed route families and reject malformed IDs.
- Preserve query and fragment values for the app's own navigation layer if needed.
- Route unknown or malformed URLs to a browser/Custom Tab fallback.
- Add navigation destinations only when the legitimate app source and destination contracts are available.

## What cannot be inferred from this bundle

- The complete server API contract for app/creator/playlist pages.
- Whether a route requires a signed-in session, device attestation, subscription, or a server-issued token.
- The encrypted app's exact screen navigation and content-fetch behavior.
