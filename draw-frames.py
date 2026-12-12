"""Draw three short, two-direction walk cycles into an empty directory."""

import argparse
from contextlib import ExitStack
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


PIVOT_X = 11
FLOOR = 21
OUTLINE = "#233348"
PIVOT = "#fcdb91"
NOSE = "#ff735c"
NEAR_SOLE = "#71d9ca"
FAR_SOLE = "#9aa8f5"


def draw_leg(pen, hip, toe, near):
    """Draw the bent strut, ankle and boot ending at the measured toe."""
    x, y = toe
    ankle = (x - 2, y - 2)
    knee = (max(hip[0], ankle[0]) + 1, (hip[1] + ankle[1]) // 2)
    metal = "#569a99" if near else "#707baa"
    boot = "#347578" if near else "#4b5783"
    pen.line((hip, knee, ankle), fill=OUTLINE, width=3)
    pen.line((hip, knee, ankle), fill=metal)
    pen.rectangle((x - 3, y - 2, x - 1, y - 1), fill=boot)
    pen.line((x - 3, y, x, y), fill=OUTLINE)
    pen.point((x, y - 1), fill=metal)


def draw_pose(phase, sliding):
    image = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    beat = phase % 3
    bob = (1, 0, 1)[beat]
    plant_x = PIVOT_X + (1, 0, -1)[beat]
    if sliding and phase == 1:
        plant_x += 2
    stance = (plant_x, FLOOR)
    swing = (PIVOT_X + (-2, 0, 2)[beat], (20, 18, 20)[beat])
    near, far = (stance, swing) if phase < 3 else (swing, stance)

    draw_leg(pen, (10, 14 + bob), far, near=False)

    # A little winding key projects behind the boiler.
    pen.line((3, 10 + bob, 8, 10 + bob), fill=OUTLINE, width=2)
    pen.rectangle((2, 8 + bob, 4, 12 + bob), fill="#a46957")
    pen.point((3, 9 + bob), fill="#f3b675")
    pen.point((3, 11 + bob), fill="#f3b675")
    pen.polygon([(7, 9 + bob), (14, 9 + bob), (15, 13 + bob),
                 (13, 15 + bob), (8, 15 + bob), (6, 13 + bob)], fill=OUTLINE)
    pen.rectangle((8, 10 + bob, 13, 13 + bob), fill="#d58a59")
    pen.line((8, 10 + bob, 13, 10 + bob), fill="#f4bd7d")
    pen.point((PIVOT_X, 12 + bob), fill=PIVOT)
    draw_leg(pen, (12, 14 + bob), near, near=True)

    # Riveted teal head, forward visor and an orange rangefinder.
    pen.line((9, 4 + bob, 7, 2 + bob), fill=OUTLINE)
    pen.point((7, 2 + bob), fill="#f4bd7d")
    pen.polygon([(8, 4 + bob), (15, 4 + bob), (17, 6 + bob),
                 (17, 8 + bob), (15, 9 + bob), (8, 9 + bob),
                 (6, 7 + bob), (6, 6 + bob)], fill=OUTLINE)
    pen.rectangle((8, 5 + bob, 14, 8 + bob), fill="#418486")
    pen.line((8, 5 + bob, 13, 5 + bob), fill="#97d7c6")
    pen.rectangle((13, 6 + bob, 16, 7 + bob), fill="#243d52")
    pen.point((15, 6 + bob), fill="#e1ffdc")
    pen.line((16, 8 + bob, 18, 8 + bob), fill="#b76350")
    pen.point((19, 8 + bob), fill=NOSE)

    # Keep both toe caps readable even when the boots cross in profile.
    pen.point(far, fill=FAR_SOLE)
    pen.point(near, fill=NEAR_SOLE)
    return image


def write_frames(out, cleanup):
    for case in ("steady", "reversed", "slide"):
        poses = [draw_pose(phase, case == "slide") for phase in range(6)]
        group = out / case
        group.mkdir()
        cleanup.callback(group.rmdir)
        for direction in ("right", "left"):
            directory = group / direction
            directory.mkdir()
            cleanup.callback(directory.rmdir)
            for index in range(6):
                phase = -index % 6 if case == "reversed" and direction == "left" else index
                pose = poses[phase]
                if direction == "left":
                    pose = ImageOps.mirror(pose)
                path = directory / f"{index}.png"
                with path.open("xb") as target:
                    cleanup.callback(path.unlink)
                    pose.save(target, format="PNG")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="a new or empty output directory")
    args = parser.parse_args()
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        if any(args.out.iterdir()):
            parser.error("output must be a new or empty directory")
        # On a failed write, remove only the entries this invocation created.
        with ExitStack() as cleanup:
            write_frames(args.out, cleanup)
            cleanup.pop_all()
    except OSError as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
