import json

from net_http_parser import HttpParser, parse_message
from net_http_parser.cli import main

REQUEST = b"POST /submit?q=1 HTTP/1.1\r\nHost: example.com\r\nContent-Length: 5\r\n\r\nhello"
CHUNKED = (
    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
    b"4\r\nWiki\r\n5\r\npedia\r\n0\r\nX-Trailer: done\r\n\r\n"
)


def test_content_length_request():
    message = parse_message(REQUEST)
    assert message.method == "POST"
    assert message.header("host") == "example.com"
    assert message.body == b"hello"


def test_chunked_response_with_trailers():
    message = parse_message(CHUNKED)
    assert message.status == 200
    assert message.body == b"Wikipedia"
    assert message.trailers == [("X-Trailer", "done")]


def test_streaming_parser():
    parser = HttpParser()
    assert parser.feed(REQUEST[:10]) == []
    messages = parser.feed(REQUEST[10:] + REQUEST)
    assert len(messages) == 2
    assert parser.pending() == 0


def test_cli(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(REQUEST)))
    assert main(["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["method"] == "POST"
