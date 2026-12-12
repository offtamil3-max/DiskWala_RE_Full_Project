package com.offtamil3.diskwalalinkhelper.links

import android.content.Intent
import android.net.Uri

/**
 * Classifies incoming intents observed in the APK analysis:
 * web/custom links, FCM deepLink extra, local video URIs, and normal launch.
 * The host app must connect DeepLink to its own navigation and data layer.
 */
object DiskWalaIncomingIntentResolver {
    private const val PUSH_DEEP_LINK_EXTRA = "diskwala.deepLink"

    sealed interface Incoming {
        data class DeepLink(val route: DiskWalaLinkResolver.Result.Content) : Incoming
        data class LocalVideo(val uri: Uri, val mimeType: String?) : Incoming
        data class External(val uri: Uri, val reason: String) : Incoming
        data object Home : Incoming
        data class Invalid(val reason: String) : Incoming
    }

    fun resolve(intent: Intent?): Incoming {
        if (intent == null || intent.action == Intent.ACTION_MAIN) return Incoming.Home

        val raw = intent.dataString
            ?: intent.getStringExtra(PUSH_DEEP_LINK_EXTRA)
            ?: return Incoming.Home

        when (val parsed = DiskWalaLinkResolver.resolve(raw)) {
            is DiskWalaLinkResolver.Result.Content -> return Incoming.DeepLink(parsed)
            is DiskWalaLinkResolver.Result.Invalid -> return Incoming.Invalid(parsed.reason)
            is DiskWalaLinkResolver.Result.External -> {
                val uri = runCatching { Uri.parse(raw) }.getOrNull()
                    ?: return Incoming.Invalid("Malformed incoming URI")
                val scheme = uri.scheme?.lowercase()
                val mime = intent.type
                if ((scheme == "content" || scheme == "file") &&
                    (mime == null || mime.startsWith("video/"))) {
                    return Incoming.LocalVideo(uri, mime)
                }
                return Incoming.External(uri, parsed.reason)
            }
        }
    }
}
