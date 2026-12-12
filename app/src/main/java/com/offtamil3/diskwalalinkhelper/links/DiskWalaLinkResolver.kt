package com.offtamil3.diskwalalinkhelper.links

import java.net.URI
import java.util.Locale

/**
 * Parses the public URL shapes observed in the supplied APK analysis.
 * This class only identifies a route; it does not fetch content or bypass
 * official-app authentication, domain verification, or backend controls.
 */
object DiskWalaLinkResolver {
    private val allowedWebHosts = setOf("diskwala.com", "www.diskwala.com")
    private val idPattern = Regex("^[a-fA-F0-9]{24}$")

    sealed interface Result {
        data class Content(val type: ContentType, val id: String, val originalUri: URI) : Result
        data class External(val originalUri: URI, val reason: String) : Result
        data class Invalid(val raw: String, val reason: String) : Result
    }

    enum class ContentType { APP, CREATOR, PLAYLIST }

    fun resolve(raw: String): Result {
        val uri = try {
            URI(raw.trim())
        } catch (_: Exception) {
            return Result.Invalid(raw, "Malformed URI")
        }

        val scheme = uri.scheme?.lowercase(Locale.ROOT)
            ?: return Result.Invalid(raw, "Missing URI scheme")

        val route: String
        val id: String

        when (scheme) {
            "https", "http" -> {
                val host = uri.host?.lowercase(Locale.ROOT)
                if (scheme != "https" || host !in allowedWebHosts) {
                    return Result.External(uri, "Not an allow-listed HTTPS DiskWala URL")
                }
                val parts = uri.path.orEmpty().split('/').filter(String::isNotEmpty)
                if (parts.size != 2) return Result.External(uri, "Not a supported content route")
                route = parts[0]
                id = parts[1]
            }
            "diskwala" -> {
                // URI form: diskwala://app/<24-hex-id>
                route = uri.host.orEmpty()
                val parts = uri.path.orEmpty().split('/').filter(String::isNotEmpty)
                if (parts.size != 1) return Result.External(uri, "Not a supported custom-scheme route")
                id = parts[0]
            }
            else -> return Result.External(uri, "Unsupported URI scheme")
        }

        val type = when (route.lowercase(Locale.ROOT)) {
            "app" -> ContentType.APP
            "creator" -> ContentType.CREATOR
            "playlist" -> ContentType.PLAYLIST
            else -> return Result.External(uri, "Unknown content route")
        }

        if (!idPattern.matches(id)) return Result.Invalid(raw, "Content ID must contain exactly 24 hexadecimal characters")
        return Result.Content(type, id, uri)
    }
}
