package com.offtamil3.diskwalalinkhelper.links

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DiskWalaLinkResolverTest {
    private val id = "0123456789abcdef01234567"

    @Test fun parsesOfficialHttpsAppLink() {
        val result = DiskWalaLinkResolver.resolve("https://www.diskwala.com/app/$id")
        assertTrue(result is DiskWalaLinkResolver.Result.Content)
        assertEquals(DiskWalaLinkResolver.ContentType.APP, (result as DiskWalaLinkResolver.Result.Content).type)
    }

    @Test fun parsesObservedOptionalWwwAndQueryFragmentShape() {
        val result = DiskWalaLinkResolver.resolve("https://diskwala.com/creator/$id?source=share#profile")
        assertTrue(result is DiskWalaLinkResolver.Result.Content)
        assertEquals(DiskWalaLinkResolver.ContentType.CREATOR, (result as DiskWalaLinkResolver.Result.Content).type)
    }

    @Test fun parsesObservedHttpPatternButDoesNotClaimVerifiedAppLink() {
        val result = DiskWalaLinkResolver.resolve("http://www.diskwala.com/playlist/$id")
        assertTrue(result is DiskWalaLinkResolver.Result.Content)
        assertEquals(DiskWalaLinkResolver.ContentType.PLAYLIST, (result as DiskWalaLinkResolver.Result.Content).type)
    }

    @Test fun parsesCustomScheme() {
        val result = DiskWalaLinkResolver.resolve("diskwala://app/$id")
        assertTrue(result is DiskWalaLinkResolver.Result.Content)
    }

    @Test fun rejectsUnknownHost() {
        val result = DiskWalaLinkResolver.resolve("https://example.com/app/$id")
        assertTrue(result is DiskWalaLinkResolver.Result.External)
    }

    @Test fun rejectsMalformedId() {
        val result = DiskWalaLinkResolver.resolve("https://www.diskwala.com/app/not-an-id")
        assertTrue(result is DiskWalaLinkResolver.Result.Invalid)
    }

    @Test fun rejectsEncodedIdAndExtraPathSegments() {
        assertTrue(DiskWalaLinkResolver.resolve("https://www.diskwala.com/app/%30$id").let { it !is DiskWalaLinkResolver.Result.Content })
        assertTrue(DiskWalaLinkResolver.resolve("https://www.diskwala.com/app/$id/extra").let { it !is DiskWalaLinkResolver.Result.Content })
    }
}
