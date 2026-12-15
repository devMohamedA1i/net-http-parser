"""Pure-Python HTTP/1.1 message parser (Content-Length and chunked)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class HttpMessage:
    start_line: str
    method: str = ""
    target: str = ""
    version: str = ""
    status: int = 0
    reason: str = ""
    headers: list = field(default_factory=list)
    body: bytes = b""
    trailers: list = field(default_factory=list)

    def header(self, name, default=None):
        lowered = name.lower()
        for key, value in self.headers:
            if key.lower() == lowered:
                return value
        return default

    def headers_all(self, name):
        lowered = name.lower()
        return [v for k, v in self.headers if k.lower() == lowered]

    def is_request(self):
        return bool(self.method)


def _parse_headers(lines, start):
    headers = []
    index = start
    while index < len(lines):
        line = lines[index]
        if line == "":
            return headers, index + 1
        if ":" not in line:
            raise ValueError(f"malformed header line: {line!r}")
        name, value = line.split(":", 1)
        headers.append((name.strip(), value.strip()))
        index += 1
    return headers, index


def _decode_chunked(data, pos):
    body = bytearray()
    trailers = []
    while True:
        line_end = data.find(b"\r\n", pos)
        if line_end == -1:
            raise ValueError("unterminated chunk size")
        size_text = data[pos:line_end].split(b";")[0].strip().decode("ascii")
        size = int(size_text, 16)
        pos = line_end + 2
        if size == 0:
            while True:
                end = data.find(b"\r\n", pos)
                if end == -1:
                    raise ValueError("unterminated trailers")
                line = data[pos:end].decode("iso-8859-1")
                pos = end + 2
                if line == "":
                    break
                name, _, value = line.partition(":")
                trailers.append((name.strip(), value.strip()))
            return bytes(body), trailers, pos
        if pos + size + 2 > len(data):
            raise ValueError("truncated chunk")
        body.extend(data[pos : pos + size])
        pos += size
        if data[pos : pos + 2] != b"\r\n":
            raise ValueError("missing CRLF after chunk")
        pos += 2


def parse_message(data):
    raw = bytes(data)
    header_end = raw.find(b"\r\n\r\n")
    if header_end == -1:
        raise ValueError("incomplete headers")
    lines = raw[:header_end].decode("iso-8859-1").split("\r\n")
    start_line = lines[0]
    message = HttpMessage(start_line=start_line)
    parts = start_line.split(" ", 2)
    if len(parts) == 3 and parts[0].startswith("HTTP/"):
        message.version = parts[0]
        message.status = int(parts[1])
        message.reason = parts[2]
    elif len(parts) == 3:
        message.method, message.target, message.version = parts
    else:
        raise ValueError(f"invalid start line: {start_line!r}")
    headers, _ = _parse_headers(lines, 1)
    message.headers = headers
    pos = header_end + 4
    transfer = (message.header("transfer-encoding") or "").lower()
    if "chunked" in transfer:
        body, trailers, pos = _decode_chunked(raw, pos)
        message.body = body
        message.trailers = trailers
    else:
        length = message.header("content-length")
        if length is not None:
            size = int(length)
            message.body = raw[pos : pos + size]
            pos += size
    message._consumed = pos
    return message


class HttpParser:
    """Incremental parser: feed bytes, pop complete messages."""

    def __init__(self):
        self._buffer = bytearray()

    def feed(self, data):
        self._buffer.extend(data)
        messages = []
        while True:
            try:
                message = parse_message(bytes(self._buffer))
            except ValueError:
                break
            messages.append(message)
            del self._buffer[: message._consumed]
        return messages

    def pending(self):
        return len(self._buffer)
