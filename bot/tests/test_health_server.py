import urllib.request

from diskwala_bot.health_server import start_health_server


def test_health_server_serves_root_and_health():
    server, thread = start_health_server(port=0)
    try:
        port = server.server_address[1]
        for path in ("/", "/health", "/healthz"):
            with urllib.request.urlopen("http://127.0.0.1:{}{}".format(port, path)) as response:
                assert response.status == 200
                assert response.read() == b"ok\n"
        try:
            urllib.request.urlopen("http://127.0.0.1:{}/missing".format(port))
            assert False, "unknown path should return 404"
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
