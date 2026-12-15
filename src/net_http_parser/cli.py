"""CLI for net-http-parser."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import HttpParser


def build_parser():
    p = argparse.ArgumentParser(
        prog="net-http-parser", description="Parse raw HTTP/1.1 messages from stdin."
    )
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _message_dict(message):
    return {
        "start_line": message.start_line,
        "method": message.method,
        "target": message.target,
        "status": message.status,
        "headers": message.headers,
        "trailers": message.trailers,
        "body": message.body.decode("utf-8", errors="replace"),
    }


def main(argv=None):
    args = build_parser().parse_args(argv)
    parser = HttpParser()
    messages = parser.feed(sys.stdin.buffer.read())
    if args.json:
        print(json.dumps([_message_dict(m) for m in messages], indent=2))
    else:
        for message in messages:
            print(message.start_line)
            for key, value in message.headers:
                print(f"{key}: {value}")
            print(f"body={message.body!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
