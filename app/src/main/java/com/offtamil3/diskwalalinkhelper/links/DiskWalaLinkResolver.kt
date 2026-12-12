package com.offtamil3.diskwalalinkhelper.links

import java.net.URI
import java.util.Locale

/**
 * Recognizes only the public DiskWala URL shapes evidenced by the supplied APK:
 * HTTP or HTTPS on diskwala.com or www.diskwala.com, with one supported route and a 24-hex ID.
 * diskwala://{app|creator|playlist}/{24-hex-id}
 *
 * Parsing a URL does not fetch content or bypass account, signature, integrity,
 * subscription, domain-association, or backend authorization checks.
 */
object DiskWalaLinkResolver {
    private val allowedWebHosts = setOf("diskwala.com", "www.diskwala.com")
    private val idPattern = Regex("^[a-fA-F0-9]{24}$")

    sealed interface Result {
        data class Content(
            val type: ContentType,
            val id: String,
            val originalUri: URI,
        ) : Result

        data class External(val originalUri: URI, val reason: String) : Result
        data class Invalid(val raw: String, val reason: String) : Result
    }

    enum class ContentType { APP, CREATOR, PLAYLIST }

    fun resolve(raw: String): Result {
        val value = raw.trim()
        if (value.isEmpty()) return Result.Invalid(raw, "Empty URI")

        val uri = try {
            URI(value)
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
                if (host !in allowedWebHosts || uri.rawUserInfo != null || uri.port != -1) {
                    return Result.External(uri, "Host or authority is not an observed DiskWala URL")
                }
                val parts = uri.rawPath.orEmpty().split('/').filter(String::isNotEmpty)
                if (parts.size != 2) return Result.External(uri, "Not a supported content route")
                route = parts[0]
                id = parts[1]
            }
            "diskwala" -> {
                if (uri.rawUserInfo != null || uri.port != -1) {
                    return Result.External(uri, "Invalid custom-scheme authority")
                }
                route = uri.host.orEmpty()
                val parts = uri.rawPath.orEmpty().split('/').filter(String::isNotEmpty)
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

        if (!idPattern.matches(id)) {
            return Result.Invalid(raw, "Content ID must contain exactly 24 hexadecimal characters")
        }
        return Result.Content(type, id, uri)
    }
}
