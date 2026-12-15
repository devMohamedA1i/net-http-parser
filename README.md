# net-http-parser

Pure-Python HTTP/1.1 request/response parser supporting Content-Length bodies, chunked transfer decoding, trailers, and incremental streaming. Written in Python for networking, protocols, proxies, and parsers, it runs locally and its test suite is fully testable offline.

## Problem

HTTP parsing edge cases (chunked encoding, trailers, pipelined messages) are easy to get subtly wrong. This parser handles the wire format directly with no dependencies.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Parse raw requests on stdin:

```bash
printf "GET / HTTP/1.1\r\nHost: example.com\r\n\r\n" | net-http-parser --json
```

3. Python API for chunked bodies:

```bash
python3 -c "from net_http_parser import parse_message; print(parse_message(b'GET / HTTP/1.1\r\nHost: x\r\n\r\n').target)"
```

## Architecture

`HttpParser.feed` buffers partial data and yields complete messages (pipelining-safe via consumed offsets); chunk sizes parse hex with extensions ignored, trailers collect after the zero chunk. Malformed headers raise `ValueError`.

## Usage

```python
from net_http_parser import parse_message

msg = parse_message(raw_bytes)
print(msg.method, msg.header("host"))
```

CLI flags: `--json` (message JSON on stdout; raw HTTP read from stdin).

## License

Apache-2.0. See [LICENSE](LICENSE).
