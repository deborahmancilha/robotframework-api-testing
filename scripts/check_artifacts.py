"""Fail closed before publication; never print matched data or fingerprints."""
import base64
import hashlib
import html
from itertools import accumulate
import json
import os
from pathlib import Path
import re
import sys
import zlib


def representations(data):
    yield data
    text = data.decode("utf-8", errors="replace")
    yield html.unescape(text).encode()
    # Robot log.html may store its strings as base64 encoded zlib blocks.
    for match in re.finditer(r'["\']([A-Za-z0-9+/]{40,}={0,2})["\']', text):
        try:
            yield zlib.decompress(base64.b64decode(match.group(1)))
        except (ValueError, zlib.error):
            pass


def check(directory):
    directory = Path(directory)
    manifest = directory / "security-fingerprints.json"
    required = [directory / name for name in ("output.xml", "log.html", "report.html", "console.txt")]
    if not manifest.is_file() or not all(p.is_file() for p in required):
        raise ValueError("Missing security evidence or reports")
    fingerprints = json.loads(manifest.read_text(encoding="utf-8"))
    if not fingerprints:
        raise ValueError("Empty security evidence")
    by_length = {}
    for length, digest, checksum in fingerprints:
        by_length.setdefault(length, {}).setdefault(checksum, set()).add(digest)
    # Environment is independent evidence, even if runtime collection regresses.
    user, password = os.getenv("API_USER", "admin"), os.getenv("API_PASSWORD", "password123")
    for value in (user, password, base64.b64encode(f"{user}:{password}".encode()).decode()):
        if value:
            raw = value.encode()
            by_length.setdefault(len(raw), {}).setdefault(sum(raw) % 256, set()).add(hashlib.sha256(raw).hexdigest())
    for path in directory.rglob("*"):
        if not path.is_file() or path == manifest:
            continue
        for data in representations(path.read_bytes()):
            sums = [0, *accumulate(data)]
            for length, checksums in by_length.items():
                for offset in range(len(data) - length + 1):
                    digests = checksums.get((sums[offset + length] - sums[offset]) % 256)
                    if digests and hashlib.sha256(data[offset:offset + length]).hexdigest() in digests:
                        raise ValueError("Sensitive data detected; publication blocked")
    return True


if __name__ == "__main__":
    try:
        check(sys.argv[1])
    except Exception:
        print("Security gate FAIL: missing/invalid evidence or sensitive data; publication blocked.")
        sys.exit(1)
    print("Security gate PASS: no registered sensitive values found.")
