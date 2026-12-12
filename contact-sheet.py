#!/usr/bin/env python3
"""Check a pair of six-frame sprite loops or draw a comparison sheet."""

import argparse
import sys
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageOps

from sheet import make_sheet, read_frame


COUNT = 6
FLOOR = 21
COLORS = {
    (252, 219, 145, 255): "pivot",
    (255, 115, 92, 255): "nose",
    (113, 217, 202, 255): "near",
    (154, 168, 245, 255): "far",
}
# (forward offset of the swinging toe from the pivot, clearance above floor)
SWING = {(-2, 1): 0, (0, 3): 1, (2, 1): 2}


class Pose(NamedTuple):
    facing: int
    phase: int
    planted: str
    toe_x: int


def read_pose(image):
    if image.mode != "RGBA":
        raise ValueError("expected RGBA pixels")
    points = {}
    for offset, pixel in enumerate(image.getdata()):
        label = COLORS.get(pixel)
        if label is not None:
            if label in points:
                raise ValueError(f"duplicate {label} pixel")
            points[label] = (offset % image.width, offset // image.width)
    if len(points) != len(COLORS):
        missing = sorted(set(COLORS.values()) - points.keys())
        raise ValueError(f"missing landmark(s): {', '.join(missing)}")

    pivot_x = points["pivot"][0]
    nose_x = points["nose"][0]
    if nose_x == pivot_x:
        raise ValueError("nose is on the pivot column")
    facing = 1 if nose_x > pivot_x else -1
    contacts = [foot for foot in ("near", "far") if points[foot][1] == FLOOR]
    if len(contacts) != 1:
        raise ValueError("expected exactly one toe on row 21")
    planted = contacts[0]
    swing_x, swing_y = points["far" if planted == "near" else "near"]
    shape = ((swing_x - pivot_x) * facing, FLOOR - swing_y)
    if shape not in SWING:
        raise ValueError(f"unrecognized swinging toe pose {shape}")
    phase = SWING[shape] + (0 if planted == "near" else 3)
    return Pose(facing, phase, planted, points[planted][0])


def check_group(group):
    issues = []
    images = {}
    for side, step in (("right", 1), ("left", -1)):
        directory = group / side
        files = {path.name for path in directory.glob("*.png")}
        if files != {f"{i}.png" for i in range(COUNT)}:
            raise ValueError(f"{directory}: expected 0.png through 5.png")
        images[side] = []
        poses = []
        for i in range(COUNT):
            frame = read_frame(directory / f"{i}.png")
            images[side].append(frame)
            try:
                pose = read_pose(frame)
            except ValueError as exc:
                raise ValueError(f"{side}/{i}.png: {exc}") from exc
            poses.append(pose)
            if pose.facing != step:
                issues.append(f"FACING {side} {i} nose points the other way")

        for i, current in enumerate(poses):
            j = (i + 1) % COUNT
            following = poses[j]
            expected = (current.phase + 1) % COUNT
            if following.phase != expected:
                issues.append(
                    f"ORDER {side} {i}->{j} phase {current.phase}->{following.phase}, "
                    f"expected {expected}"
                )
            if current.planted == following.planted:
                # The frame origin advances one world pixel per tick, even at the seam.
                slide = abs(following.toe_x - current.toe_x + step)
                if slide:
                    issues.append(f"SLIDE {side} {i}->{j} {current.planted} {slide} px")

    for i, (right, left) in enumerate(zip(images["right"], images["left"])):
        pairs = zip(ImageOps.mirror(right).getdata(), left.getdata())
        if any(r != l and (r[3] or l[3]) for r, l in pairs):
            issues.append(f"MIRROR left {i} differs from reflected right {i}")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="measure one left/right loop pair")
    check.add_argument("group", type=Path)
    sheet = commands.add_parser("sheet", help="draw the three example pairs together")
    sheet.add_argument("frames", type=Path)
    sheet.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "sheet":
            make_sheet(args.frames, args.output)
            print(f"Wrote {args.output}")
            return 0
        issues = check_group(args.group)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        print(f"INPUT {exc}", file=sys.stderr)
        return 2
    if issues:
        for issue in issues:
            print(issue)
        print(f"FAIL {args.group.name} ({len(issues)} findings)")
        return 1
    print(f"PASS {args.group.name} (12 frames, both loop seams checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
