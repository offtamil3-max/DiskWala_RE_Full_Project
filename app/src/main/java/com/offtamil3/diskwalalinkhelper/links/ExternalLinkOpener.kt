package com.offtamil3.diskwalalinkhelper.links

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.browser.customtabs.CustomTabsIntent

/** Opens ordinary HTTP(S) links in Custom Tabs, then the default browser. */
object ExternalLinkOpener {
    fun open(context: Context, rawUrl: String): Boolean {
        val uri = runCatching { Uri.parse(rawUrl.trim()) }.getOrNull() ?: return false
        val scheme = uri.scheme?.lowercase()
        if ((scheme != "https" && scheme != "http") || uri.host.isNullOrBlank()) return false

        return try {
            CustomTabsIntent.Builder().build().launchUrl(context, uri)
            true
        } catch (_: ActivityNotFoundException) {
            openBrowser(context, uri)
        } catch (_: Exception) {
            openBrowser(context, uri)
        }
    }

    private fun openBrowser(context: Context, uri: Uri): Boolean = runCatching {
        context.startActivity(
            Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        )
    }.isSuccess
}
