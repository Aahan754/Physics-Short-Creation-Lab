from pathlib import Path

from studio.blender.render_utils import PNG_IEND, PNG_SIGNATURE, is_complete_png


def make_test_png(path, width=1080, height=1920):
    header = (
        PNG_SIGNATURE
        + (13).to_bytes(4, "big")
        + b"IHDR"
        + width.to_bytes(4, "big")
        + height.to_bytes(4, "big")
    )
    path.write_bytes(header + bytes(13) + PNG_IEND)


def test_complete_png_with_expected_dimensions_is_accepted(tmp_path):
    frame = tmp_path / "frame_0001.png"
    make_test_png(frame)
    assert is_complete_png(frame, 1080, 1920)


def test_png_with_wrong_dimensions_is_rejected(tmp_path):
    frame = tmp_path / "frame_0001.png"
    make_test_png(frame, width=720, height=1280)
    assert not is_complete_png(frame, 1080, 1920)


def test_truncated_png_is_rejected(tmp_path):
    frame = tmp_path / "frame_0001.png"
    make_test_png(frame)
    frame.write_bytes(frame.read_bytes()[:-8])
    assert not is_complete_png(frame, 1080, 1920)


def test_non_png_file_is_rejected(tmp_path):
    frame = tmp_path / "frame_0001.png"
    frame.write_bytes(b"not a png file" * 5)
    assert not is_complete_png(frame, 1080, 1920)
