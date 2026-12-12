"""Lay out both directions at their original size and an integer zoom."""

import os
import stat
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


def read_frame(path: Path) -> Image.Image:
    """Verify one complete, still PNG before decoding its pixels."""
    try:
        if not path.is_file():
            raise ValueError(f"{path}: expected a regular PNG file")
        with path.open("rb") as stream:
            with Image.open(stream, formats=("PNG",)) as source:
                if source.size != (24, 24) or source.n_frames != 1:
                    raise ValueError(f"{path}: expected a single 24x24 PNG frame")
                source.verify()
            # Pillow checks data chunks but stops before the IEND checksum.
            stream.seek(-8, 1)
            if stream.read(13) != b"\x00\x00\x00\x00IEND\xaeB\x60\x82":
                raise ValueError(f"{path}: incomplete or invalid PNG ending")
            stream.seek(0)
            with Image.open(stream, formats=("PNG",)) as source:
                return source.copy()
    except (OSError, SyntaxError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def make_sheet(frames: Path, output: Path) -> None:
    groups = ("steady", "reversed", "slide")
    frame_size = 24
    floor = 22  # The first row below a planted sole.
    margin = 16
    strip_x = 114
    native_step = 30
    zoom_x = strip_x + 6 * native_step + 24
    zoom_step = 76
    top = 92
    row_height = 78
    group_gap = 8
    width = zoom_x + 6 * zoom_step + margin
    height = top + 6 * row_height + 2 * group_gap + margin

    paper = "#faf9f5"
    ink = "#243248"
    muted = "#4c5a68"
    canvas = Image.new("RGB", (width, height), paper)
    pen = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=23)
    label = ImageFont.load_default(size=14)
    small = ImageFont.load_default(size=11)

    pen.text((margin, 9), "Walk cycle review", fill=ink, font=title)
    pen.text((margin, 40), "The line under each sprite marks the floor.",
             fill=muted, font=small)
    pen.text((margin + 4, 67), "Clip / facing", fill=muted, font=label)
    strips = ((strip_x, native_step, 1, "Original size (1x)"),
              (zoom_x, zoom_step, 3, "Nearest neighbor (3x)"))
    for start, step, _, heading in strips:
        pen.text((start, 55), heading, fill=ink, font=label)
        for index in range(6):
            pen.text((start + index * step + step // 2, 80), str(index),
                     anchor="mm", fill=muted, font=small)

    target = Path(os.path.realpath(output))
    try:
        output_stat = target.stat()
    except FileNotFoundError:
        output_stat = None
    if output_stat is not None and not stat.S_ISREG(output_stat.st_mode):
        raise ValueError(f"{output}: expected a regular output file")
    for group_index, group in enumerate(groups):
        group_y = top + group_index * (2 * row_height + group_gap)
        pen.rounded_rectangle(
            (margin, group_y, width - margin, group_y + 2 * row_height - 1),
            radius=6, fill="#e1e6e7"
        )
        pen.line((margin + 6, group_y + row_height, width - margin - 6,
                  group_y + row_height), fill="#cbd3d6")
        for direction_index, direction in enumerate(("right", "left")):
            row_y = group_y + direction_index * row_height
            pen.text((margin + 8, row_y + 21), group.capitalize(),
                     fill=ink, font=label)
            pen.text((margin + 8, row_y + 42), direction,
                     fill=muted, font=small)
            for index in range(6):
                path = frames / group / direction / f"{index}.png"
                if output_stat is not None and os.path.samestat(output_stat, path.stat()):
                    raise ValueError(f"{output}: output would overwrite an input frame")
                sprite = read_frame(path).convert("RGBA")
                for start, step, scale, _ in strips:
                    size = frame_size * scale
                    x = start + index * step + (step - size) // 2
                    y = row_y + (row_height - size) // 2
                    tile = sprite if scale == 1 else sprite.resize(
                        (size, size), Image.Resampling.NEAREST
                    )
                    canvas.paste(tile, (x, y), tile)
                    pen.line((x, y + floor * scale, x + size - 1, y + floor * scale),
                             fill="#9faeb4")

    # Finish writing on the same filesystem before replacing a previous sheet.
    with TemporaryDirectory(dir=target.parent) as folder:
        staged = Path(folder) / "sheet.png"
        canvas.save(staged, format="PNG")
        if output_stat is not None:
            if not os.access(target, os.W_OK):
                raise PermissionError(f"{target}: output is read-only")
            staged.chmod(stat.S_IMODE(output_stat.st_mode))
        staged.replace(target)
