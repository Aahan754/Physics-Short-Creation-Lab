"""Small, Blender-independent helpers for validating rendered frame files."""
import os


PNG_SIGNATURE = bytes((137, 80, 78, 71, 13, 10, 26, 10))
PNG_IEND = bytes((0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130))


def is_complete_png(path, width, height):
    """Return true only for a PNG with the expected dimensions and IEND trailer."""
    try:
        if os.path.getsize(path) < 45:
            return False
        with open(path, "rb") as handle:
            header = handle.read(24)
            handle.seek(-12, os.SEEK_END)
            trailer = handle.read(12)
        return (
            len(header) == 24
            and header[:8] == PNG_SIGNATURE
            and header[12:16] == b"IHDR"
            and int.from_bytes(header[16:20], "big") == int(width)
            and int.from_bytes(header[20:24], "big") == int(height)
            and trailer == PNG_IEND
        )
    except (OSError, ValueError, TypeError):
        return False
