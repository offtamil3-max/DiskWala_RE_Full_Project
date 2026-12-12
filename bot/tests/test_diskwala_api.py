import httpx

from diskwala_bot.diskwala_api import DiskWalaAPI, APIError, extract_media_url
from diskwala_bot.links import ParsedLink

ID = "6aa325f206ba7ea03d1e7718"
CODE = "abc123"


def make_client(handler):
    transport = httpx.MockTransport(handler)
    return httpx.Client(transport=transport)


def test_resolve_short():
    def handler(request):
        assert request.url.path.endswith("/public/c/{}".format(CODE))
        return httpx.Response(200, json={"id": ID})

    api = DiskWalaAPI(base_url="https://udapi.diskwala.com/api/v1/", client=make_client(handler))
    ident = api.resolve_short(CODE)
    assert ident == ID


def test_resolve_short_invalid():
    api = DiskWalaAPI(base_url="https://udapi.diskwala.com/api/v1/")
    try:
        api.resolve_short("bad code!")
        assert False
    except APIError:
        pass


def test_resolve_file_link():
    def handler(request):
        assert request.url.path.endswith("/file/temp_info")
        assert request.method == "POST"
        body = request.read()
        assert b'"id":"' in body
        return httpx.Response(
            200,
            json={
                "fileInfo": {
                    "_id": ID,
                    "extension": "mp4",
                    "name": "clip.mp4",
                    "size": 12345,
                    "type": "video/mp4",
                },
                "uploader": {"_id": "u1", "name": "creator"},
            },
        )

    api = DiskWalaAPI(base_url="https://udapi.diskwala.com/api/v1/", client=make_client(handler))
    parsed = ParsedLink(route="app", ident=ID, url="https://www.diskwala.com/app/{}".format(ID))
    kind, entity, media_url = api.resolve_link(parsed)
    assert kind == "file"
    assert entity["id"] == ID
    assert entity["name"] == "clip.mp4"
    assert media_url is None


def test_resolve_file_link_with_media_url():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "fileInfo": {"_id": ID, "extension": "mp4", "name": "clip.mp4", "size": 1, "type": "video/mp4"},
                "uploader": {"_id": "u1", "name": "creator"},
                "downloadUrl": "https://cdn.example.com/{}".format(ID),
            },
        )

    api = DiskWalaAPI(base_url="https://udapi.diskwala.com/api/v1/", client=make_client(handler))
    parsed = ParsedLink(route="app", ident=ID, url="https://www.diskwala.com/app/{}".format(ID))
    kind, entity, media_url = api.resolve_link(parsed)
    assert kind == "file"
    assert media_url == "https://cdn.example.com/{}".format(ID)


def test_extract_media_url_nested():
    data = {"a": {"b": [{"url": "https://x/y.mp4"}]}}
    assert extract_media_url(data) == "https://x/y.mp4"


def test_api_error_on_http_500():
    def handler(request):
        return httpx.Response(500, json={"message": "boom"})

    api = DiskWalaAPI(base_url="https://udapi.diskwala.com/api/v1/", client=make_client(handler))
    try:
        api.file_info(ID)
        assert False
    except APIError as exc:
        assert "boom" in str(exc)
