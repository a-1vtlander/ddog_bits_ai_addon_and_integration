"""Stand-in for the browser: talks to ttyd's websocket through the add-on's nginx.

Usage: terminal_client.py JSON
  {"host": ..., "steps": [[wait_for_text, line_to_type_or_null], ...]}
Prints the terminal output with escape sequences removed.
"""

import base64
import json
import os
import re
import socket
import struct
import sys
import time


def send(sock, payload):
    mask = os.urandom(4)
    size = len(payload)
    header = bytes([0x82])
    if size < 126:
        header += bytes([0x80 | size])
    else:
        header += bytes([0x80 | 126]) + struct.pack(">H", size)
    sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) < size:
        raise EOFError("websocket closed")
    return data


def receive(stream):
    first, second = read_exact(stream, 2)
    size = second & 0x7F
    if size == 126:
        size = struct.unpack(">H", read_exact(stream, 2))[0]
    elif size == 127:
        size = struct.unpack(">Q", read_exact(stream, 8))[0]
    return first & 0x0F, read_exact(stream, size)


def clean(raw):
    text = raw.decode(errors="replace")
    text = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b.", "", text)
    return text.replace("\r", "")


def main():
    spec = json.loads(sys.argv[1])
    sock = socket.create_connection((spec["host"], 8099), timeout=5)
    stream = sock.makefile("rb")
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall(
        (
            f"GET /ws HTTP/1.1\r\nHost: {spec['host']}\r\nUpgrade: websocket\r\n"
            "Connection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Protocol: tty\r\n\r\n"
        ).encode()
    )
    status = stream.readline().decode()
    if " 101 " not in status:
        sys.exit(f"websocket upgrade failed: {status.strip()}")
    while stream.readline() not in (b"\r\n", b""):
        pass
    send(sock, json.dumps({"AuthToken": "", "columns": 250, "rows": 50}).encode())

    output = b""
    seen = 0
    for wait_for, line in spec["steps"]:
        deadline = time.time() + spec.get("timeout", 30)
        while wait_for not in clean(output)[seen:]:
            if time.time() > deadline:
                print(clean(output))
                sys.exit(f"timed out waiting for {wait_for!r}")
            try:
                opcode, payload = receive(stream)
            except (socket.timeout, EOFError):
                print(clean(output))
                sys.exit(f"terminal closed or went quiet waiting for {wait_for!r}")
            if opcode == 0x8:
                print(clean(output))
                sys.exit("server closed the terminal")
            if payload[:1] == b"0":
                output += payload[1:]
        seen = len(clean(output))
        if line is not None:
            send(sock, b"0" + line.encode() + b"\r")
    print(clean(output))


main()
