#!/usr/bin/env python3
"""news-image-20261206 entrypoint.

The finished front page (entry.png, drawn by render.py from the
verified headlines in headlines.json) is committed next to this
file. The program copies it to the output directory, then validates
the copy against the competition's image gate and fails loudly if
it violates it:

  - a whole PNG (every chunk present with a valid CRC, ending in
    IEND) or a whole JPEG (ending in the EOI marker),
  - at most 1 MiB and at most 1024x1024 pixels.

A copy of fixed bytes is the same bytes on every run, so the two
grader runs agree. Standard library only; no network.
"""

import binascii
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
MAX_DIM = 1024
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_dimensions(data):
    """(width, height) if data is a whole, CRC-valid PNG, else None."""
    if data[:8] != PNG_SIG:
        return None
    pos, width, height, saw_idat, saw_iend = 8, None, None, False, False
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if end > len(data):
            return None
        chunk = data[pos + 4:end - 4]
        crc_stored = struct.unpack(">I", data[end - 4:end])[0]
        if binascii.crc32(chunk) & 0xFFFFFFFF != crc_stored:
            return None
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", chunk[4:12])
        elif ctype == b"IDAT":
            saw_idat = True
        elif ctype == b"IEND":
            saw_iend = True
            if end != len(data):
                # Trailing bytes after IEND: not a whole PNG.
                return None
            return (width, height) if saw_idat and width else None
        pos = end
    return None


def jpeg_dimensions(data):
    """(width, height) if data is a whole JPEG ending in EOI, else None."""
    if data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seg_len
    return None


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)

    with open(dst, "rb") as fh:
        data = fh.read()
    size = png_dimensions(data) or jpeg_dimensions(data)
    if size is None:
        print("entry.png is not a whole PNG or JPEG", file=sys.stderr)
        return 1
    width, height = size
    if len(data) > MAX_BYTES:
        print("entry.png is %d bytes, over the 1 MiB limit" % len(data),
              file=sys.stderr)
        return 1
    if width > MAX_DIM or height > MAX_DIM:
        print("entry.png is %dx%d, over the 1024x1024 limit"
              % (width, height), file=sys.stderr)
        return 1
    print("wrote %s: %dx%d, %d bytes" % (dst, width, height, len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
