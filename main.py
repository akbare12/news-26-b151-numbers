"""Entry point for the make.fun news-image-20261126 bounty (b151, layout V147).

This module is intentionally standard-library only: the grader runs it in an
environment with no third-party packages installed, so importing PIL, numpy or
anything else would fail the run before a single byte is copied. All it does
is copy the pre-rendered ``entry.png`` (produced at build time by ``gen.py``,
which does use Pillow) from this repository into the output directory the
grader designates through the ``MAKEFUN_OUTPUT_DIR`` environment variable.

The copy is verified before the process exits: the destination must exist,
must be byte-identical to the source (SHA-256 compared), must be at most
1 MiB, and its PNG header must declare exactly 1024x1024 pixels. Any failure
aborts with a non-zero exit code and a message on stderr, so a broken entry
can never silently pass as a successful run. The output directory defaults
to a local ``out`` folder when the environment variable is unset, which is
what a plain local run uses; the grader always sets it explicitly.

Layout V147 ("SPINE BANDS"): masthead, two-line DATE CHECK strip, a
horizontal timeline strip, three full-width hero bands stacked top to bottom
(Macy's parade, Hormuz mine claim, Trump tariff rebound), a 5x2 grid of ten
story cards, and a bottom split of world map (left) versus ALSO list (right),
closed by a sources footer. Fifty stories across thirteen regions, every
story carrying a literal [C], [R] or [CL] tag, and every 25 November item in
ALSO carrying an explicit "25 Nov" date plus a [CL] tag.
"""
import hashlib
import os
import shutil
import struct
import sys

ENTRY_NAME = "entry.png"
MAX_BYTES = 1024 * 1024
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def _fail(message):
    """Print an error to stderr and exit non-zero so the grader notices."""
    print("main.py: ERROR: " + message, file=sys.stderr)
    sys.exit(1)


def _png_dimensions(path):
    """Read width and height straight out of a PNG IHDR chunk (stdlib only).

    Only the first 33 bytes are read: the 8-byte PNG signature, the 4-byte
    IHDR length, the 4-byte chunk type, then width and height as two
    big-endian unsigned 32-bit integers starting at offset 16.
    """
    with open(path, "rb") as handle:
        header = handle.read(33)
    if len(header) < 33 or header[:8] != b"\x89PNG\r\n\x1a\n":
        _fail("source is not a PNG file: " + path)
    if header[12:16] != b"IHDR":
        _fail("PNG file has no IHDR chunk where expected: " + path)
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def _sha256(path):
    """Return the hex SHA-256 digest of a file, streamed in 64 KiB blocks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(65536)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def main():
    """Copy entry.png to MAKEFUN_OUTPUT_DIR and verify the copy end to end."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, ENTRY_NAME)
    if not os.path.isfile(source):
        _fail("entry.png is missing from the repository: " + source)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    destination = os.path.join(out_dir, ENTRY_NAME)
    os.makedirs(out_dir, exist_ok=True)
    width, height = _png_dimensions(source)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        _fail("entry.png is %dx%d, expected %dx%d"
              % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
    source_bytes = os.path.getsize(source)
    if source_bytes > MAX_BYTES:
        _fail("entry.png is %d bytes, over the 1 MiB limit" % source_bytes)
    source_hash = _sha256(source)
    shutil.copyfile(source, destination)
    dest_hash = _sha256(destination)
    if dest_hash != source_hash:
        _fail("copied file hash mismatch: %s != %s" % (dest_hash, source_hash))
    if os.path.getsize(destination) != source_bytes:
        _fail("copied file size mismatch after copy")
    print("main.py: copied %s (%d bytes, %dx%d, sha256 %s) to %s"
          % (ENTRY_NAME, source_bytes, width, height, source_hash, destination))
    return 0


if __name__ == "__main__":
    sys.exit(main())
