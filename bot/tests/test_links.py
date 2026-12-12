from diskwala_bot import links

ID = "6aa325f206ba7ea03d1e7718"


def test_parse_https_app_link():
    text = "https://www.diskwala.com/app/{}".format(ID)
    parsed = links.parse_link(text)
    assert parsed is not None
    assert parsed.route == "app"
    assert parsed.ident == ID
    assert parsed.scheme == "http"
    assert parsed.url == text


def test_parse_app_link_with_query_and_fragment():
    text = "https://diskwala.com/app/{}/?utm_source=x#top".format(ID)
    parsed = links.parse_link(text)
    assert parsed is not None
    assert parsed.route == "app"
    assert parsed.ident == ID


def test_parse_scheme_link():
    parsed = links.parse_link("diskwala://creator/{}".format(ID))
    assert parsed is not None
    assert parsed.route == "creator"
    assert parsed.ident == ID
    assert parsed.scheme == "diskwala"
    assert parsed.url == "https://www.diskwala.com/creator/{}".format(ID)


def test_parse_short_link_dus():
    parsed = links.parse_link("https://dskw.us/abc123")
    assert parsed is not None
    assert parsed.route == "short"
    assert parsed.ident == "abc123"


def test_parse_short_link_c_route():
    parsed = links.parse_link("https://www.diskwala.com/c/abc123?x=1")
    assert parsed is not None
    assert parsed.route == "short"
    assert parsed.ident == "abc123"


def test_parse_bare_dus_code():
    parsed = links.parse_link("dskw.us/abc123")
    assert parsed is not None
    assert parsed.route == "short"
    assert parsed.ident == "abc123"


def test_parse_generic_url_returns_none():
    assert links.parse_link("https://example.com/watch?v=x") is None


def test_invalid_id_rejected():
    text = "https://www.diskwala.com/app/shortid"
    assert links.parse_link(text) is None


def test_invalid_route_rejected():
    text = "https://www.diskwala.com/foo/{}".format(ID)
    assert links.parse_link(text) is None


def test_extract_urls():
    text = "look at https://a.com/x and diskwala://app/{}".format(ID)
    urls = links.extract_urls(text)
    assert urls[0] == "https://a.com/x"
    assert urls[1] == "diskwala://app/{}".format(ID)


def test_extract_urls_strips_trailing_punct():
    assert links.extract_urls("see https://a.com/x.") == ["https://a.com/x"]


def test_is_valid_id():
    assert links.is_valid_id(ID)
    assert not links.is_valid_id("abc")


def test_is_valid_short_code():
    assert links.is_valid_short_code("abc-123_X")
    assert not links.is_valid_short_code("")
