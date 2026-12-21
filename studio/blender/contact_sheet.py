"""Build a compact contact sheet from rendered Blender PNG frames."""
import glob
import math
import os
import sys
from PIL import Image, ImageDraw


def main():
    frames_dir, output = sys.argv[1], sys.argv[2]
    paths = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
    if not paths:
        raise RuntimeError("No rendered frames available for contact sheet")
    count = min(9, len(paths))
    picks = [paths[round(i * (len(paths)-1) / max(1, count-1))] for i in range(count)]
    thumbs = []
    for path in picks:
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((240, 426), Image.Resampling.LANCZOS)
            thumbs.append(im.copy())
    sheet = Image.new("RGB", (720, 852), (12, 18, 28))
    draw = ImageDraw.Draw(sheet)
    for i, im in enumerate(thumbs):
        x, y = (i % 3) * 240, (i // 3) * 426
        sheet.paste(im, (x, y))
        draw.rectangle((x, y, x+239, y+425), outline=(210, 210, 210), width=1)
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    sheet.save(output, quality=92)


if __name__ == "__main__":
    main()
