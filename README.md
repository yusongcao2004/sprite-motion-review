# Sprite motion review

English · [简体中文](README.zh-CN.md) · [Deutsch](README.de.md)

I use a six-frame robot walk to check four things I can miss by eye. Is the robot facing the right way? Do the poses play in order, even when the loop starts over? Does the left walk mirror the right? Does a planted foot stay still on the ground?

![The three robot walks, facing right and left, at native size and 3× zoom](contact-sheet.png)

I use `steady` as the reference. In the left row of `reversed`, the nose still points left, but the poses play backwards. In `slide`, I moved the planted teal toe in frame 1. The orange nose, brass rivet and two toe colors are the landmarks the checker reads. [The pose table and foot measurements are in answers.md.](answers.md)

## Check a walk

I ran these commands from the repository root on macOS with Python 3.9.6 and Pillow 11.3.0. They use `/usr/bin/python3` by default. If my copy of Pillow is in another Python environment, I set the `PYTHON` environment variable to that interpreter first.

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/steady
```

I get `PASS steady` and exit code 0 for the 12 frames. To see the checker catch the misplaced toe, I run the same check on `slide`.

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/slide
```

I get four findings and exit code 1. The first is `SLIDE right 0->1 near 2 px`. The toe moves from column 12 to 13 inside the frame while the robot advances one pixel to the right. On the ground, the toe moves from column 12 to 14. An unreadable or invalid frame gives exit code 2.

## Redraw the example

I use a new temporary directory for the 36 frames and the contact sheet. I run these lines in the same shell.

```sh
work=$(mktemp -d)
"${PYTHON:-/usr/bin/python3}" -B draw-frames.py "$work/frames"
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py sheet "$work/frames" "$work/review.png"
```

## Run the tests

```sh
tests/run.sh
```

I use these measurements for this palette, this six-pose side view and one pixel of travel per frame. I haven't tested whether people can spot either fault unaided.
