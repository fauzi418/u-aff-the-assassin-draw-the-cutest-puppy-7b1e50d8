"""Draw the Cutest Puppy -- entry program.

This entry is a supplied PNG image, not a picture drawn by code.
``main.py`` validates the image file ``entry.png`` that sits next to
this script and copies it through to the output directory as
``entry.png``.  The judged artifact is the copied PNG itself.

Only the Python 3 standard library is used.  No network access,
no randomness, and no drawing code: validation is deterministic
and the copy is byte-for-byte identical to the source.
"""

import os
import shutil
import struct

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024  # 1 MiB file-size limit for the entry image
MAX_DIMENSION = 1024


def validate_entry(path):
    """Check *path* and return a list of problems (empty when valid)."""
    problems = []

    if not os.path.isfile(path):
        problems.append("entry.png not found next to main.py")
        return problems

    try:
        size = os.path.getsize(path)
    except OSError as exc:
        problems.append("cannot stat entry.png: %s" % exc)
        return problems

    if size > MAX_BYTES:
        problems.append(
            "entry.png is %d bytes, over the %d byte limit" % (size, MAX_BYTES)
        )

    try:
        with open(path, "rb") as handle:
            header = handle.read(33)
    except OSError as exc:
        problems.append("cannot read entry.png: %s" % exc)
        return problems

    if header[:8] != PNG_MAGIC:
        problems.append("entry.png does not start with the PNG magic bytes")
        return problems

    if len(header) < 33:
        problems.append("entry.png is too short to hold an IHDR chunk")
        return problems

    length, chunk_type = struct.unpack(">I4s", header[8:16])
    if chunk_type != b"IHDR" or length != 13:
        problems.append("entry.png has no valid IHDR chunk")
        return problems

    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or width > MAX_DIMENSION:
        problems.append(
            "width %d is out of range (1..%d)" % (width, MAX_DIMENSION)
        )
    if height <= 0 or height > MAX_DIMENSION:
        problems.append(
            "height %d is out of range (1..%d)" % (height, MAX_DIMENSION)
        )

    return problems


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")

    problems = validate_entry(source)
    if problems:
        raise SystemExit("invalid entry: " + "; ".join(problems))

    output_dir = os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, "entry.png")

    shutil.copyfile(source, destination)
    copied = os.path.getsize(destination)
    print("copied entry.png (%d bytes) to %s" % (copied, destination))


if __name__ == "__main__":
    main()
